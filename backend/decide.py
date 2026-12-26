# Decides what to do next. The LLM tells us what the customer means,
# but only the code in this file chooses the action.
#
# chat["details"] is the bot's memory. The important parts are:
#   asked  what we last asked for: day, slot, address, line1, landmark, pincode,
#          prepaid, return_or_day, confirm, resolved or help
#   plan   the TMS change we are preparing: reattempt, address, payment-mode or rto
#
# decide() returns the next step and the replies to send:
#   "reply"  just answer        "save"     do the plan in the TMS
#   "ops"    send to a person   "opt_out"  STOP          "close"  end the chat

from datetime import date, timedelta

import rules
import tms_client

MAX_UNCLEAR = 3
SMALL_TALK = ("thanks", "confirm_yes", "confirm_no", "off_topic", "unclear")


def ask(chat, what, *before):
    """Remember what we are asking for. "before" is said first."""
    details = chat["details"]
    details["asked"] = what
    if what == "day":
        tomorrow = rules.now_in_india().date() + timedelta(days=1)
        offered = rules.nearest_good_date(tomorrow, None, rules.now_in_india())
        details["offered_date"] = offered.isoformat()
    return "reply", [*before, question_name(details)]


def question_name(details):
    if details["asked"] == "confirm":
        return "confirm_" + details["plan"]
    return "ask_" + details["asked"]


def ask_again(chat, *before):
    """Repeat our last question."""
    return ask(chat, chat["details"].get("asked") or "day", *before)


def forget(details, *names):
    for name in names:
        details.pop(name, None)


def open_chat(chat):
    """Choose the first message from the reason the delivery failed."""
    first_message, what_we_ask = {
        "CUSTOMER_NOT_REACHABLE": ("open_not_reachable", "day"),
        "FUTURE_DELIVERY_REQUESTED": ("open_future", "day"),
        "ADDRESS_ISSUE": ("open_address", "address"),
        "COD_NOT_READY": ("open_cod", "prepaid"),
        "CUSTOMER_REFUSED": ("open_refused", "return_or_day"),
    }.get(chat["reason_code"], ("open_not_reachable", "day"))
    ask(chat, what_we_ask)
    return first_message


def waits_for_person(chat):
    """The ops team must answer this chat, unless it's there only because of silence."""
    return chat["state"] == "NeedsOps" and chat["escalation_reason"] != "no_reply"


def decide(chat, meaning, new_address):
    details = chat["details"]
    intent = meaning.intent

    if intent == "opt_out":
        return "opt_out", ["opted_out"]

    # A change is on its way to the TMS, so don't start another one
    if chat["state"] == "Saving":
        return "reply", ["saving_late"]

    if waits_for_person(chat) and not new_address and intent in SMALL_TALK \
            and chat["details"].get("asked") != "confirm":
        return "reply", ["to_human"]
    if chat["resolved_at"] and not new_address and intent in SMALL_TALK:
        if details.get("asked") == "resolved" and intent == "confirm_no":
            forget(details, "date", "slot")
            return ask(chat, "help")
        forget(details, "asked")
        return "reply", ["welcome"]
    if chat["outcome"] == "returned":
        # The TMS would let us book a returned parcel, so we must stop it here
        return "ops", ["to_human"]

    if new_address:
        return take_address(chat, new_address)
    if intent == "reschedule":
        return take_day(chat, meaning)
    if intent == "confirm_yes":
        return said_yes(chat)
    if intent == "confirm_no":
        return said_no(chat)
    if intent == "prepaid":
        return offer_prepaid(chat)
    if intent in ("refuse", "not_ordered"):
        return offer_return(chat, intent)
    if intent == "wrong_address":
        forget(details, "line1", "landmark", "pincode")
        return ask(chat, "address")
    if intent in ("wants_human", "already_received"):
        return "ops", ["to_human"]
    if intent == "abuse":
        return "close", ["close_politely"]
    if intent == "asks_discount":
        return ask_again(chat, "no_discount")
    if intent == "off_topic":
        return ask_again(chat, "off_topic")
    if intent == "thanks":
        return ask_again(chat)

    # We didn't understand. After a few times, a person should help.
    details["unclear"] = details.get("unclear", 0) + 1
    if details["unclear"] >= MAX_UNCLEAR:
        return "ops", ["to_human"]
    return ask_again(chat, "unclear")


def take_day(chat, meaning=None):
    """Collect a day and a slot, then ask the customer to confirm."""
    details = chat["details"]
    now = rules.now_in_india()

    if meaning:
        new_date = rules.find_date(meaning.day, meaning.day_number, now.date())
        if new_date:
            details["date"] = new_date.isoformat()
        elif meaning.slot and details.get("asked") == "day" and not details.get("date"):
            details["date"] = details["offered_date"]  # "evening" means: yes, that day, evening
        if meaning.slot:
            details["slot"] = meaning.slot

        # Finish the address first. We remember the day for afterwards.
        if details.get("plan") == "address":
            return ask_again(chat)

    details["plan"] = "reattempt"
    if not details.get("date"):
        return ask(chat, "day")

    before = []
    wanted = date.fromisoformat(details["date"])
    problem = rules.date_problem(wanted, details.get("slot"), now)
    if problem:
        good_date = rules.nearest_good_date(wanted, details.get("slot"), now)
        details["date"] = good_date.isoformat()
        before = [problem]

    if not details.get("slot"):
        return ask(chat, "slot", *before)
    return ask(chat, "confirm", *before)


def take_address(chat, new_address):
    """Collect the parts of an address, then ask the customer to confirm."""
    details = chat["details"]
    details.update(new_address)
    details["plan"] = "address"

    pincode = details.get("pincode")
    if pincode and len(pincode) != 6:
        forget(details, "pincode")
        details["asked"] = "pincode"
        return "reply", ["bad_pincode"]
    if "pincode" in new_address and not tms_client.can_deliver_to(chat["tms_key"], pincode):
        forget(details, "pincode")
        details["asked"] = "pincode"
        return "reply", ["not_serviceable"]

    for part in ("line1", "landmark", "pincode"):
        if not details.get(part):
            return ask(chat, part)
    return ask(chat, "confirm")


def offer_prepaid(chat):
    details = chat["details"]
    if chat["payment_mode"] != "COD":
        return ask(chat, "day", "already_prepaid")
    if details.get("asked") == "confirm" and details.get("plan") == "payment-mode":
        return "save", []  # "Yes, send the link" is a yes
    details["plan"] = "payment-mode"
    return ask(chat, "confirm")


def offer_return(chat, intent):
    details = chat["details"]
    if details.get("asked") == "confirm" and details.get("plan") == "rto":
        return "save", []  # "Yes, cancel it" is a yes
    details["plan"] = "rto"
    if intent == "not_ordered":
        details["reason"] = "Customer says they did not order it"
        return ask(chat, "confirm", "check_family")
    details["reason"] = "Customer does not want it"
    return ask(chat, "confirm")


def said_yes(chat):
    details = chat["details"]
    asked = details.get("asked")
    if asked == "confirm":
        if details["plan"] == "reattempt":
            # Time has passed since we asked, so check the day again
            step, replies = take_day(chat)
            if replies != ["confirm_reattempt"]:
                return step, replies
        return "save", []
    if asked == "day":
        details["date"] = details["offered_date"]
        return take_day(chat)
    if asked == "prepaid":
        return offer_prepaid(chat)
    return ask_again(chat)


def said_no(chat):
    details = chat["details"]
    if details.get("asked") == "confirm" and details["plan"] == "address":
        forget(details, "line1", "landmark", "pincode")
        return ask(chat, "address")
    if details.get("asked") in ("address", "line1", "landmark", "pincode"):
        return ask_again(chat)

    # They want another day, or changed their mind about paying online or returning
    forget(details, "plan", "date", "slot")
    ask(chat, "day")
    return "reply", ["ask_other_day"]
