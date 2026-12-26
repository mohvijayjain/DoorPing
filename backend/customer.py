# What the customer's chat page needs. The link has a long random id that
# nobody can guess, so the customer doesn't have to sign in.

from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import chat
import rules
from database import connect
from replies import BUTTONS, BUTTONS_FOR, DAY_NAMES, SLOT_NAMES, day_text

router = APIRouter(prefix="/api/chats")


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=500)


@router.get("/{chat_id}")
def show_chat(chat_id: UUID):
    chat_id = chat.newest_chat_id(chat_id)
    if chat_id is None:
        raise HTTPException(404, "No such conversation")

    parcel = chat.load_chat(chat_id)
    details = parcel["details"]
    language = parcel["language"]
    with connect() as db:
        messages = db.execute(
            """SELECT id, kind, text, created_at FROM timeline
               WHERE conversation_id = %s AND kind IN ('customer', 'bot', 'ops') ORDER BY id""",
            (chat_id,),
        ).fetchall()

    booked = None
    if parcel["outcome"] == "rescued" and parcel["resolved_at"]:
        booked = {"day": day_text(details["date"], language), "slot": SLOT_NAMES[language][details["slot"]]}

    # Send only what the page shows. The phone number and address stay here.
    return {
        "brand": parcel["brand"],
        "awb": parcel["awb"],
        "cash_to_pay": parcel["cod_amount"] if parcel["payment_mode"] == "COD" else 0,
        "language": language,
        "messages": messages,
        "booked": booked,
        "stopped": parcel["state"] == "OptedOut",
        **choices(parcel),
    }


def choices(parcel):
    """The buttons and days that fit the last question."""
    nothing = {"buttons": [], "days": [], "slots": []}
    language = parcel["language"]
    asked = parcel["details"].get("asked")
    if parcel["human_takeover"] or parcel["state"] in ("Saving", "OptedOut", "Closed") \
            or chat.rules_for_chat.waits_for_person(parcel):
        return nothing

    if asked in ("day", "slot"):
        now = rules.now_in_india()
        dates = [now.date() + timedelta(days=days) for days in range(rules.DAYS_AHEAD + 1)]
        return {
            "buttons": [],
            "days": [
                {"name": DAY_NAMES[language][date.weekday()], "date": f"{date.day}/{date.month}"}
                for date in dates if rules.date_problem(date, None, now) is None
            ],
            "slots": list(SLOT_NAMES[language].values()),
        }
    return {**nothing, "buttons": [BUTTONS[name][language] for name in BUTTONS_FOR.get(asked, [])]}


@router.post("/{chat_id}/messages")
def send_message(chat_id: UUID, message: Message):
    if chat.handle_message(chat_id, message.text) is None:
        raise HTTPException(404, "No such conversation")
    return show_chat(chat_id)
