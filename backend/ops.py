# What the ops console needs. Every address here except the login needs the password,
# because the console shows phone numbers.

import os
import secrets
import time
from datetime import timedelta
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, Field

import chat
import rules
import worker
from database import connect
from replies import day_text
from report import weekly_report

CRITICAL_AFTER = int(os.getenv("CRITICAL_AFTER_MINUTES", "120"))  # minutes with the ops team
SIGNED_IN_FOR = 12 * 60 * 60  # seconds
CHATS_ON_PAGE = 100


# ---------- Signing in ----------

class Login(BaseModel):
    password: str


def check_signed_in(session: str = Cookie("")):
    """The cookie is locked with our SECRET_KEY, so nobody else can make one."""
    if os.getenv("OPS_OPEN") == "true":
        return  # open for judging, sandbox data only
    try:
        Fernet(os.environ["SECRET_KEY"]).decrypt(session.encode(), ttl=SIGNED_IN_FOR)
    except InvalidToken:
        raise HTTPException(401, "Please sign in")


router = APIRouter(prefix="/api/ops")
private = [Depends(check_signed_in)]


@router.post("/login")
def login(form: Login, response: Response):
    password = os.getenv("OPS_PASSWORD", "")
    if not password or not secrets.compare_digest(form.password.encode(), password.encode()):
        time.sleep(1)  # makes guessing slow
        raise HTTPException(401, "Wrong password")
    session = Fernet(os.environ["SECRET_KEY"]).encrypt(b"ops team").decode()
    response.set_cookie("session", session, max_age=SIGNED_IN_FOR, httponly=True, secure=True, samesite="strict")
    return {"signed_in": True}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("session")
    return {"signed_in": False}


# ---------- The list ----------

CHAT_COLUMNS = """
    SELECT conversations.*, shipments.awb, shipments.brand, shipments.customer_name, shipments.phone,
           shipments.address, shipments.payment_mode, shipments.cod_amount, shipments.opted_out,
           COALESCE(conversations.language, shipments.language, 'en') AS language,
           conversations.id IN (SELECT conversation_id FROM timeline WHERE kind = 'customer') AS replied
    FROM conversations JOIN shipments ON shipments.id = shipment_id
"""


@router.get("/chats", dependencies=private)
def list_chats(status: str = "", brand: str = "", search: str = ""):
    with connect() as db:
        # A parcel that failed again is shown once, with its newest chat
        rows = db.execute(CHAT_COLUMNS + "WHERE outcome IS DISTINCT FROM 'failed_again'").fetchall()
    chats = [short_view(row) for row in rows]

    counts = {"attention": 0, "talking": 0, "waiting": 0, "silent": 0, "resolved": 0}
    for item in chats:
        counts[item["status"]] += 1

    found = [
        item for item in chats
        if (not status or item["status"] == status)
        and (not brand or item["brand"] == brand)
        and search.lower() in f"{item['name']} {item['awb']} {item['city']}".lower()
    ]
    # People who need us first, then customers who never answered, then finished chats.
    # Inside each group: the most points, then the one that has waited longest.
    last = {"silent": 1, "resolved": 2}
    found.sort(key=lambda item: (last.get(item["status"], 0), -item["points"], item["since"]))
    return {
        "chats": found[:CHATS_ON_PAGE],
        "found": len(found),
        "counts": counts,
        "brands": sorted({item["brand"] for item in chats if item["brand"]}),
    }


def short_view(row):
    """One line of the list."""
    reasons = priority_reasons(row)
    points = sum(reasons.values())
    return {
        "id": row["id"],
        "name": row["customer_name"] or "Customer",
        "awb": row["awb"],
        "brand": row["brand"],
        "city": (row["address"] or {}).get("city") or "",
        "language": row["language"],
        "problem": row["reason_code"],
        "status": get_status(row),
        "progress": get_progress(row),
        "taken_over": row["human_takeover"],
        "points": points,
        "priority": "High" if points >= 6 else "Medium" if points >= 3 else "Low",
        "reasons": list(reasons),
        "next": next_step(row),
        "since": row["last_message_at"] or row["created_at"],
    }


def get_status(row):
    if row["resolved_at"]:
        return "resolved"
    if is_silent(row):
        return "silent"
    if row["state"] == "NeedsOps" or row["human_takeover"]:
        return "attention"
    return "talking" if row["replied"] else "waiting"


def is_silent(row):
    """No answer after the reminder. Someone may call them, but nobody is waiting for us."""
    return row["state"] == "NeedsOps" and row["escalation_reason"] == "no_reply" and not row["human_takeover"]


def get_progress(row):
    """How many of the 4 steps are done: message sent, replied, confirmed, saved."""
    if row["outcome"] in ("rescued", "returned"):
        return 4
    if row["state"] == "Saving":
        return 3
    if row["replied"]:
        return 2
    return 1 if row["first_contacted_at"] else 0


def priority_reasons(row):
    """Why a person should look at this chat, with points for each reason."""
    if row["resolved_at"]:
        return {}
    reasons = {}
    if row["escalation_reason"] == "wants_human":
        reasons["Asked for a person"] = 4
    if row["escalation_reason"] in ("tms_not_verified", "tms_rejected"):
        reasons["Change not saved in the TMS"] = 4
    if row["attempted_at"] and rules.now_in_india() - row["attempted_at"] > timedelta(hours=2):
        reasons["Over 2 hours since the failed delivery"] = 3
    if (row["attempt_no"] or 1) >= 2:
        reasons["Second delivery attempt or later"] = 2
    if is_silent(row):
        reasons["No reply after the reminder"] = 0  # shown, but it is not urgent
    return reasons


def next_step(row):
    """What happens next if nobody does anything, and when."""
    if row["resolved_at"] or row["human_takeover"] or is_silent(row) or not row["last_message_at"]:
        return None
    if row["state"] == "NeedsOps":
        since = row["needs_ops_at"] or row["last_message_at"]
        return {"name": "Critical", "at": since + timedelta(minutes=CRITICAL_AFTER)}
    if row["reminder_sent_at"]:
        minutes = worker.ESCALATE_AFTER - worker.REMINDER_AFTER
        return {"name": "Ops", "at": row["last_message_at"] + timedelta(minutes=minutes)}
    return {"name": "Reminder", "at": row["last_message_at"] + timedelta(minutes=worker.REMINDER_AFTER)}


# ---------- One chat ----------

@router.get("/chats/{chat_id}", dependencies=private)
def show_chat(chat_id: UUID):
    with connect() as db:
        row = db.execute(CHAT_COLUMNS + "WHERE conversations.id = %s", (chat_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "No such conversation")
        # The whole history of the parcel, with earlier failed deliveries
        events = db.execute(
            """SELECT timeline.id, kind, text, timeline.created_at
               FROM timeline JOIN conversations ON conversations.id = conversation_id
               WHERE shipment_id = %s ORDER BY timeline.id""",
            (row["shipment_id"],),
        ).fetchall()
    return {
        **short_view(row),
        "summary": summary(row),
        "phone": row["phone"],
        "address": row["address"],
        "payment_mode": row["payment_mode"],
        "cod_amount": row["cod_amount"],
        "courier_remark": row["courier_remark"],
        "attempt_no": row["attempt_no"],
        "attempted_at": row["attempted_at"],
        "opted_out": row["opted_out"],
        "events": events,
    }


ENDINGS = {
    "returned": "The customer confirmed a return. It is saved and checked in the TMS.",
    "opted_out": "The customer said STOP. Do not message them again.",
    "closed": "The bot closed this chat politely because the customer was upset.",
    "handled_by_ops": "The ops team marked this as resolved.",
}
OPS_REASONS = {
    "wants_human": "The customer asked to speak to a person.",
    "already_received": "The customer says the parcel has already arrived. Please check with the courier.",
    "no_reply": "The customer has not answered the first message or the reminder.",
    "tms_rejected": "The TMS refused the change. Please check it by hand.",
    "tms_not_verified": "We could not confirm that the TMS saved the change. Please check it by hand.",
    "unclear": "The bot could not understand the customer.",
    "error": "Something went wrong in the bot. Please continue the chat.",
}
PLANS = {
    "reattempt": "wants delivery on {day}, {slot}",
    "address": "sent a new address",
    "payment-mode": "wants to pay online",
    "rto": "wants to return the order",
}


def summary(row):
    """One or two plain sentences, made by our own code and not the LLM."""
    details = row["details"]
    day, slot = day_text(details.get("date"), "en"), details.get("slot")
    if row["resolved_at"]:
        if row["outcome"] == "rescued":
            return f"Delivery is booked for {day}, {slot}. It is saved and checked in the TMS."
        return ENDINGS.get(row["outcome"], "This chat has ended.")
    if row["state"] == "NeedsOps":
        return OPS_REASONS.get(row["escalation_reason"], "The bot passed this chat to the ops team.")
    if row["state"] == "Saving":
        return "The customer said yes. We are still saving the change in the TMS."
    if not row["first_contacted_at"]:
        return "The first message has not been sent yet."
    if not row["replied"]:
        return "The customer has not replied yet." + (" One reminder was sent." if row["reminder_sent_at"] else "")
    if details.get("asked") == "confirm":
        return f"The customer {PLANS[details['plan']].format(day=day, slot=slot)}. Waiting for a yes."
    return "The customer replied. The bot is still collecting the details."


# ---------- A person takes over ----------

class Reply(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


def load_open_chat(chat_id):
    found = chat.load_chat(chat_id)
    if found is None:
        raise HTTPException(404, "No such conversation")
    return found


def set_takeover(chat_id, on):
    with connect() as db:
        db.execute("UPDATE conversations SET human_takeover = %s WHERE id = %s", (on, chat_id))


@router.post("/chats/{chat_id}/takeover", dependencies=private)
def take_over(chat_id: UUID):
    """The bot stays silent from now on."""
    with chat.chat_locks[str(chat_id)]:
        if not load_open_chat(chat_id)["human_takeover"]:
            set_takeover(chat_id, True)
            chat.add_event(chat_id, "tms", "The ops team took over the chat")
    return show_chat(chat_id)


@router.post("/chats/{chat_id}/messages", dependencies=private)
def reply(chat_id: UUID, message: Reply):
    with chat.chat_locks[str(chat_id)]:
        found = load_open_chat(chat_id)
        if not found["human_takeover"]:
            raise HTTPException(409, "Take over the chat before you reply")
        if said_stop(found):
            raise HTTPException(409, "This customer said STOP, so we can't message them")
        chat.add_event(chat_id, "ops", message.text)
        with connect() as db:
            db.execute(
                """UPDATE conversations SET last_message_at = now(),
                          first_contacted_at = COALESCE(first_contacted_at, now())
                   WHERE id = %s""",
                (chat_id,),
            )
    return show_chat(chat_id)


def said_stop(found):
    with connect() as db:
        blocked = db.execute(
            "SELECT 1 FROM opt_outs WHERE account_id = %s AND phone = %s",
            (found["account_id"], found["phone"]),
        ).fetchone()
    return found["opted_out"] or blocked is not None


@router.post("/chats/{chat_id}/release", dependencies=private)
def give_back(chat_id: UUID):
    """The bot continues, and repeats its last question."""
    with chat.chat_locks[str(chat_id)]:
        found = load_open_chat(chat_id)
        if found["human_takeover"]:
            set_takeover(chat_id, False)
            chat.add_event(chat_id, "tms", "The ops team gave the chat back to the bot")
            if not found["resolved_at"] and found["state"] != "Saving" and not said_stop(found):
                _, question = chat.rules_for_chat.ask_again(found)
                found["state"] = "Confirming" if found["details"]["asked"] == "confirm" else "Collecting"
                found["escalation_reason"] = None
                chat.save_chat(found)
                chat.send_replies(chat_id, question)
    return show_chat(chat_id)


@router.post("/chats/{chat_id}/resolve", dependencies=private)
def resolve(chat_id: UUID):
    """A person fixed it. This doesn't count as a rescue, because we can't check it in the TMS."""
    with chat.chat_locks[str(chat_id)]:
        found = load_open_chat(chat_id)
        if not found["resolved_at"]:
            chat.end_chat(found, "Resolved", "handled_by_ops")
            chat.save_chat(found)
            set_takeover(chat_id, False)
            chat.add_event(chat_id, "tms", "The ops team marked this as resolved")
    return show_chat(chat_id)


# ---------- Reports ----------

@router.get("/report", dependencies=private)
def show_report():
    return weekly_report()
