# Runs one customer message through all the steps, using LangGraph:
#
#   understand -> decide -> save to the TMS -> reply
#
# Phone numbers and addresses never enter the graph, because LangSmith could
# record them. They stay in Postgres, and each step reads what it needs from there.

import re
import threading
from collections import defaultdict
from typing import TypedDict

import requests
from langgraph.graph import END, START, StateGraph
from psycopg.types.json import Jsonb

import decide as rules_for_chat
import rules
import tms_client
from database import connect, get_tms_key
from replies import guess_language, write_reply
from safety import hide_personal_details, is_stop
from understand import Meaning, read_with_rules, understand

# One lock for each chat, so two messages are never handled at the same time
chat_locks = defaultdict(threading.RLock)


# ---------- Reading and saving a chat ----------

def load_chat(chat_id):
    """Read a chat with everything we know about its parcel."""
    with connect() as db:
        chat = db.execute(
            """SELECT shipments.*, shipments.language AS preferred_language, conversations.*
               FROM conversations JOIN shipments ON shipments.id = shipment_id
               WHERE conversations.id = %s""",
            (chat_id,),
        ).fetchone()
        if chat:
            chat["tms_key"] = get_tms_key(db, chat["account_id"])
            chat["language"] = chat["language"] or chat["preferred_language"] or "en"
    return chat


def save_chat(chat):
    with connect() as db:
        db.execute(
            """UPDATE conversations
               SET state = %s, language = %s, details = %s, outcome = %s,
                   escalation_reason = %s, needs_ops_at = %s, resolved_at = %s
               WHERE id = %s""",
            (
                chat["state"], chat["language"], Jsonb(chat["details"]), chat["outcome"],
                chat["escalation_reason"], chat["needs_ops_at"], chat["resolved_at"], chat["id"],
            ),
        )


def add_event(chat_id, kind, text):
    with connect() as db:
        db.execute(
            "INSERT INTO timeline (conversation_id, kind, text) VALUES (%s, %s, %s)",
            (chat_id, kind, text),
        )


def end_chat(chat, state, outcome):
    chat["state"] = state
    chat["outcome"] = outcome
    chat["resolved_at"] = rules.now_in_india()


def send_to_ops(chat, reason):
    if chat["state"] != "NeedsOps":
        chat["needs_ops_at"] = rules.now_in_india()
    chat["state"] = "NeedsOps"
    chat["escalation_reason"] = reason
    chat["resolved_at"] = None
    add_event(chat["id"], "tms", f"Sent to the ops team: {reason.replace('_', ' ')}")


def send_replies(chat_id, names):
    """Write the replies in the customer's language, save them, and return them."""
    chat = load_chat(chat_id)
    text = " ".join(write_reply(name, chat) for name in names)
    add_event(chat_id, "bot", text)
    with connect() as db:
        db.execute(
            """UPDATE conversations
               SET last_message_at = now(), first_contacted_at = COALESCE(first_contacted_at, now())
               WHERE id = %s""",
            (chat_id,),
        )
    return [text]


# ---------- The graph ----------

class State(TypedDict, total=False):
    chat_id: str
    text: str           # personal details are already hidden
    meaning: Meaning    # already known for STOP and addresses, so the LLM is skipped
    next_step: str
    replies: list[str]  # names of replies, not the full text


def understand_step(state):
    if state["meaning"]:
        return {}

    asked = load_chat(state["chat_id"])["details"].get("asked", "nothing")
    meaning, cost = understand(state["text"], asked)

    with connect() as db:
        db.execute(
            "UPDATE conversations SET cost_inr = cost_inr + %s WHERE id = %s",
            (cost, state["chat_id"]),
        )
    parts = [meaning.intent, meaning.day, meaning.slot]
    add_event(state["chat_id"], "agent", "Understood: " + ", ".join(p for p in parts if p).replace("_", " "))
    return {"meaning": meaning}


def decide_step(state):
    chat = load_chat(state["chat_id"])
    new_address = chat["details"].pop("new_address", None)
    was_resolved = chat["resolved_at"]

    next_step, replies = rules_for_chat.decide(chat, state["meaning"], new_address)

    if next_step == "ops":
        send_to_ops(chat, state["meaning"].intent)
    elif next_step == "close":
        end_chat(chat, "Closed", "closed")
    elif next_step == "reply" and replies != ["welcome"] and not rules_for_chat.waits_for_person(chat) \
            and chat["state"] != "Saving":
        chat["state"] = "Confirming" if chat["details"].get("asked") == "confirm" else "Collecting"
        chat["resolved_at"] = None  # a finished chat opens again
        if was_resolved and chat["details"].get("asked") != "help":
            chat["outcome"] = None  # "I need more help" doesn't undo a booking
    save_chat(chat)
    return {"next_step": next_step, "replies": replies}


def block_customer(chat):
    """Remember that this customer said STOP, and end the chat."""
    with connect() as db:
        db.execute("UPDATE shipments SET opted_out = TRUE WHERE id = %s", (chat["shipment_id"],))
        db.execute(
            "INSERT INTO opt_outs (account_id, phone) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (chat["account_id"], chat["phone"] or chat["awb"]),
        )
    end_chat(chat, "OptedOut", "opted_out")
    save_chat(chat)


def opt_out_step(state):
    """STOP: block the customer in our database first, then tell the TMS."""
    chat = load_chat(state["chat_id"])
    block_customer(chat)
    send_change(chat, "opt-out", {})
    return {}


def save_step(state):
    """The customer said yes, so make the change in the TMS."""
    chat = load_chat(state["chat_id"])
    details = chat["details"]
    action = details["plan"]
    data = {
        "reattempt": {"date": details.get("date"), "slot": details.get("slot")},
        "address": {
            "line1": details.get("line1"),
            "landmark": details.get("landmark"),
            "city": chat["address"]["city"],
            "pincode": details.get("pincode"),
        },
        "payment-mode": {},
        "rto": {"reason": details.get("reason")},
    }[action]

    chat["state"] = "Saving"
    save_chat(chat)
    result = send_change(chat, action, data)

    if result == "done":
        return {"replies": finish_change(chat["id"], action)}
    if result == "failed":
        send_to_ops(chat, "tms_rejected")
        save_chat(chat)
        return {"replies": ["to_human"]}
    return {"replies": ["saving_late"]}  # the worker keeps trying


graph = StateGraph(State)
graph.add_node("understand", understand_step)
graph.add_node("decide", decide_step)
graph.add_node("opt_out", opt_out_step)
graph.add_node("save", save_step)

graph.add_edge(START, "understand")
graph.add_edge("understand", "decide")
graph.add_conditional_edges(
    "decide",
    lambda state: state["next_step"],
    {"opt_out": "opt_out", "save": "save", "reply": END, "ops": END, "close": END},
)
graph.add_edge("opt_out", END)
graph.add_edge("save", END)
flow = graph.compile()


# ---------- Changes in the TMS ----------

def send_change(chat, action, data):
    """Save the change in our database, then send it. Return done, pending or failed."""
    key = tms_client.make_key()
    with connect() as db:
        write_id = db.execute(
            """INSERT INTO tms_writes (conversation_id, action, data, key)
               VALUES (%s, %s, %s, %s) RETURNING id""",
            (chat["id"], action, Jsonb(data), key),
        ).fetchone()["id"]

    # If we crash from here on, the worker finds the pending row and uses the same key
    error = None
    try:
        saved = tms_client.ACTIONS[action](chat["tms_key"], chat["awb"], **data, key=key)
        status = "done" if saved else "pending"
    except requests.HTTPError as problem:
        # The TMS understood us and said no. Trying again won't help.
        status = "failed"
        error = f"TMS said {problem.response.status_code}"
    except Exception as problem:
        status = "pending"
        error = type(problem).__name__

    with connect() as db:
        db.execute(
            """UPDATE tms_writes SET status = %s, tries = 1, last_error = %s,
                      verified_at = CASE WHEN %s = 'done' THEN now() END
               WHERE id = %s""",
            (status, error, status, write_id),
        )
    add_event(chat["id"], "tms", {
        "done": f"Saved and checked in the TMS: {action}",
        "pending": f"No clear answer from the TMS, will try again: {action}",
        "failed": f"The TMS refused: {action}",
    }[status])
    return status


def finish_change(chat_id, action):
    """The TMS has the change. Update our own data and choose what to say."""
    chat = load_chat(chat_id)
    details = chat["details"]
    replies = ["saved_" + action]
    details.pop("plan", None)
    details.pop("asked", None)

    if action == "reattempt":
        end_chat(chat, "Resolved", "rescued")
        details["asked"] = "resolved"  # the reply ends with "Is your issue resolved?"
    elif action == "rto":
        end_chat(chat, "Resolved", "returned")
    else:
        # A new address or online payment doesn't book a delivery, so ask for a day too
        with connect() as db:
            if action == "address":
                address = {name: details[name] for name in ("line1", "landmark", "pincode")}
                address["city"] = chat["address"]["city"]
                db.execute("UPDATE shipments SET address = %s WHERE id = %s", (Jsonb(address), chat["shipment_id"]))
            else:
                db.execute("UPDATE shipments SET payment_mode = 'PREPAID_PENDING' WHERE id = %s", (chat["shipment_id"],))
        _, question = rules_for_chat.take_day(chat)
        chat["state"] = "Confirming" if details["asked"] == "confirm" else "Collecting"
        replies += question

    save_chat(chat)
    return replies


# ---------- What the rest of the app calls ----------

def start_chat(chat_id):
    """Send the first message. Safe to call twice."""
    with chat_locks[str(chat_id)]:
        chat = load_chat(chat_id)
        if chat["first_contacted_at"] or chat["state"] == "OptedOut":
            return []

        # They may have said STOP somewhere else. The TMS list doesn't tell us,
        # so look at the parcel itself before we write to them.
        if tms_client.get_shipment(chat["tms_key"], chat["awb"])["opted_out"]:
            block_customer(chat)
            add_event(chat_id, "tms", "Not contacted: this customer opted out before")
            return []

        first_message = rules_for_chat.open_chat(chat)
        save_chat(chat)
        return send_replies(chat_id, [first_message])


def said_stop_before(chat):
    """Did this customer say STOP on another parcel, or directly to Dellivery?"""
    with connect() as db:
        blocked = db.execute(
            "SELECT 1 FROM opt_outs WHERE account_id = %s AND phone = %s",
            (chat["account_id"], chat["phone"] or chat["awb"]),
        ).fetchone()
    if blocked:
        return True
    # If we wrote first, start_chat() has already asked the TMS
    if chat["first_contacted_at"]:
        return False
    return tms_client.get_shipment(chat["tms_key"], chat["awb"])["opted_out"]


def newest_chat_id(chat_id):
    """If the parcel failed again, the customer should continue in the newer chat."""
    with connect() as db:
        row = db.execute(
            """SELECT id FROM conversations
               WHERE shipment_id = (SELECT shipment_id FROM conversations WHERE id = %s)
               ORDER BY attempted_at DESC LIMIT 1""",
            (chat_id,),
        ).fetchone()
    return row["id"] if row else None


def find_new_address(text, details):
    """Read an address with our own code, or return None."""
    asked = details.get("asked")
    about_address = details.get("plan") == "address" or asked in ("address", "line1", "landmark", "pincode")

    has_house_number = rules.ADDRESS_CLUE.search(text) and re.search(r"\d", text)
    if about_address or has_house_number:
        found = rules.read_address(text)
        if found:
            return found

    # We asked for one part, and they sent just that, like "SBI ATM"
    if asked in ("line1", "landmark") and read_with_rules(text)[0].intent == "unclear":
        return {asked: text.strip()}
    return None


def handle_message(chat_id, text):
    """Handle one customer message. Return the bot's replies, or None if there is no such chat."""
    chat_id = newest_chat_id(chat_id)
    if chat_id is None:
        return None

    with chat_locks[str(chat_id)]:
        chat = load_chat(chat_id)
        add_event(chat_id, "customer", text)

        stop = is_stop(text)
        if chat["state"] == "OptedOut" or (chat["human_takeover"] and not stop):
            return []
        if not stop and said_stop_before(chat):
            block_customer(chat)
            add_event(chat_id, "tms", "No reply sent: this customer opted out before")
            return []

        meaning = None
        safe_text = hide_personal_details(text, chat["customer_name"])
        new_address = None if stop else find_new_address(text, chat["details"])

        if stop:
            meaning = Meaning(intent="opt_out")
        elif new_address:
            chat["details"]["new_address"] = new_address
            meaning = Meaning(intent="unclear")  # decide() uses the address instead
            safe_text = "[ADDRESS]"
        elif rules.ADDRESS_CLUE.search(text):
            # Maybe part of an address. Don't show it to the LLM, use the word rules.
            meaning, _ = read_with_rules(text)
            safe_text = "[ADDRESS]"
            if meaning.intent == "unclear":
                meaning = Meaning(intent="wrong_address")  # ask for the full address

        chat["language"] = guess_language(text, chat["language"])
        save_chat(chat)

        try:
            result = flow.invoke({
                "chat_id": str(chat_id),
                "text": safe_text,
                "meaning": meaning,
            })
            replies = result["replies"]
        except Exception as error:
            # Never leave the customer without an answer
            print(f"Chat problem: {type(error).__name__}")
            chat = load_chat(chat_id)
            send_to_ops(chat, "error")
            save_chat(chat)
            replies = ["to_human"]
        return send_replies(chat_id, replies)
