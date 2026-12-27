# Whole conversations, with the fake TMS and no LLM. "Today" is Friday 25 December.

import pytest

import chat
import database
import fake_tms
import understand
import worker
from fake_tms import make_delivery


@pytest.fixture
def talk(db):
    """Start a chat, send messages, and get the last reply."""
    account_id = database.save_account(db, "test-key")

    def start_and_send(reason, *messages, language="en"):
        delivery = make_delivery("AWB1")
        delivery["reason_code"] = reason
        delivery["customer"]["preferred_language"] = language
        talk.id = worker.save_delivery(db, account_id, delivery)
        replies = chat.start_chat(talk.id)
        for message in messages:
            replies = chat.handle_message(talk.id, message)
        return replies[0] if replies else None

    talk = start_and_send
    return talk


def parcel():
    return fake_tms.shipments["AWB1"]


def test_books_only_after_yes(talk):
    reply = talk("CUSTOMER_NOT_REACHABLE", "tomorrow evening works")
    assert "Saturday, 26 December" in reply and "evening" in reply
    assert parcel()["changes"] == []  # nothing is saved before the customer agrees

    reply = chat.handle_message(talk.id, "Yes, correct")[0]
    assert reply.startswith("Delivery rescheduled")
    assert parcel()["next_attempt"] == {"date": "2026-12-26", "slot": "evening"}
    assert chat.load_chat(talk.id)["outcome"] == "rescued"


def test_asks_for_the_missing_slot(talk):
    assert "What time" in talk("FUTURE_DELIVERY_REQUESTED", "tomorrow")
    assert "Confirm delivery" in chat.handle_message(talk.id, "morning")[0]


def test_yes_to_the_day_we_offered(talk):
    talk("CUSTOMER_NOT_REACHABLE")
    assert "What time on Saturday" in chat.handle_message(talk.id, "Yes")[0]


def test_sunday_offers_monday(talk):
    reply = talk("CUSTOMER_NOT_REACHABLE", "sunday evening")
    assert "don't deliver on Sundays" in reply and "Monday, 28 December" in reply
    chat.handle_message(talk.id, "Yes")
    assert parcel()["next_attempt"] == {"date": "2026-12-28", "slot": "evening"}


def test_changes_mind_before_and_after_booking(talk):
    talk("CUSTOMER_NOT_REACHABLE", "tomorrow evening", "monday morning", "yes")
    assert parcel()["next_attempt"] == {"date": "2026-12-28", "slot": "morning"}

    reply = chat.handle_message(talk.id, "afternoon")[0]
    assert "afternoon" in reply and "Confirm delivery" in reply
    chat.handle_message(talk.id, "yes")
    assert parcel()["next_attempt"] == {"date": "2026-12-28", "slot": "afternoon"}


def test_no_means_nothing_is_saved(talk):
    assert "Which day" in talk("CUSTOMER_NOT_REACHABLE", "tomorrow evening", "No")
    assert parcel()["changes"] == []


def test_wrong_pincode_then_right_one(talk):
    reply = talk("ADDRESS_ISSUE", "Flat 302, Shanti Apartments, near SBI ATM, pincode 41102")
    assert "6-digit" in reply
    reply = chat.handle_message(talk.id, "Sorry, it is 411021")[0]
    assert "Flat 302, Shanti Apartments, SBI ATM, 411021" in reply

    reply = chat.handle_message(talk.id, "Yes, correct")[0]
    assert "address has been updated" in reply and "preferred delivery date" in reply
    assert parcel()["address"] == {
        "line1": "Flat 302, Shanti Apartments", "landmark": "SBI ATM", "city": "Pune", "pincode": "411021",
    }


def test_asks_for_the_landmark(talk):
    assert "landmark" in talk("ADDRESS_ISSUE", "Flat 302, Shanti Apartments, 411021")
    assert "HDFC Bank, 411021" in chat.handle_message(talk.id, "HDFC Bank")[0]


def test_pincode_we_do_not_serve(talk):
    assert "don't deliver to this pincode" in talk("ADDRESS_ISSUE", "Flat 1, near SBI ATM, 999999")
    assert parcel()["changes"] == []


def test_pay_online_then_book(talk):
    talk("COD_NOT_READY", "Can I pay online instead?", "yes", "tomorrow morning", "yes")
    assert parcel()["changes"] == ["payment-mode", "reattempt"]


def test_return_only_after_yes(talk):
    assert "like to return this order" in talk("CUSTOMER_REFUSED", "I don't want it anymore, return it")
    assert parcel()["changes"] == []
    chat.handle_message(talk.id, "yes")
    assert parcel()["status"] == "RTO_CONFIRMED"

    # The TMS would allow this booking, so our code must refuse it
    reply = chat.handle_message(talk.id, "deliver tomorrow evening")[0]
    assert "forwarded to our support team" in reply
    assert parcel()["changes"] == ["rto"]


def test_stop(talk, db):
    assert talk("CUSTOMER_NOT_REACHABLE", "STOP") == "You will no longer receive messages from us."
    assert parcel()["changes"] == ["opt-out"]
    assert db.execute("SELECT phone FROM opt_outs").fetchone()["phone"] == "phone-AWB1"
    assert chat.handle_message(talk.id, "hello") == []


def test_no_reply_if_they_opted_out_and_write_first(db):
    chat_id = worker.save_delivery(db, database.save_account(db, "test-key"), make_delivery("AWB1"))
    parcel()["opted_out"] = True  # they said STOP to Dellivery, not to us
    assert chat.handle_message(chat_id, "hii") == []
    assert chat.load_chat(chat_id)["state"] == "OptedOut"


def test_no_reply_if_they_said_stop_on_another_parcel_and_write_first(db):
    account_id = database.save_account(db, "test-key")
    chat_id = worker.save_delivery(db, account_id, make_delivery("AWB1"))
    db.execute("INSERT INTO opt_outs (account_id, phone) VALUES (%s, 'phone-AWB1')", (account_id,))
    assert chat.handle_message(chat_id, "tomorrow evening") == []


def test_stop_works_when_the_tms_is_down(talk, db):
    talk("CUSTOMER_NOT_REACHABLE")
    fake_tms.problems.extend(["500"] * 10)
    assert chat.handle_message(talk.id, "STOP") == ["You will no longer receive messages from us."]
    assert db.execute("SELECT opted_out FROM shipments").fetchone()["opted_out"] is True
    assert db.execute("SELECT status FROM tms_writes").fetchone()["status"] == "pending"


def test_abuse_closes_without_opting_out(talk):
    assert "sorry for the trouble" in talk("CUSTOMER_REFUSED", "You people are useless idiots, stop wasting my time")
    assert parcel()["changes"] == []


def test_never_promises_a_discount(talk):
    assert "Discounts are unavailable" in talk("CUSTOMER_REFUSED", "Give me 20% discount and I will accept it")


def test_off_topic_comes_back_to_the_delivery(talk):
    reply = talk("CUSTOMER_NOT_REACHABLE", "What is the cricket score today?")
    assert "only help with" in reply and "preferred delivery date" in reply


def test_a_person_can_take_over(talk, db):
    talk("CUSTOMER_NOT_REACHABLE")
    db.execute("UPDATE conversations SET human_takeover = TRUE")
    assert chat.handle_message(talk.id, "tomorrow evening") == []


@pytest.mark.parametrize("message, yes, expected", [
    ("Haan chahiye. parso shaam mein aa jao bhaiya", "Haan sahi hai", "Monday, 28 December, shaam ki delivery confirm ho gayi hai."),
    ("हाँ चाहिए, परसों शाम में आ जाइए।", "हाँ, सही है", "सोमवार, 28 दिसंबर, शाम की डिलीवरी कन्फ़र्म हो गई है।"),
    ("ஆம் வேண்டும். நாளை மறுநாள் மாலை வாருங்கள்.", "ஆம், சரி", "திங்கட்கிழமை, 28 டிசம்பர், மாலை டெலிவரி உறுதி செய்யப்பட்டது."),
])
def test_replies_in_the_customers_language(talk, message, yes, expected):
    # The day after tomorrow is a Sunday, so the bot offers Monday
    talk("CUSTOMER_NOT_REACHABLE", message)
    assert chat.handle_message(talk.id, yes)[0].startswith(expected)
    assert parcel()["next_attempt"] == {"date": "2026-12-28", "slot": "evening"}


# When the TMS has problems

def test_lost_reply_books_once(talk):
    talk("CUSTOMER_NOT_REACHABLE", "tomorrow evening")
    fake_tms.problems.extend([None, "lost reply"])
    assert chat.handle_message(talk.id, "yes")[0].startswith("Delivery rescheduled")
    assert parcel()["changes"] == ["reattempt"]


def test_never_says_booked_when_not_sure(talk, db):
    talk("CUSTOMER_NOT_REACHABLE", "tomorrow evening")
    fake_tms.problems.extend(["500"] * 5)
    assert "not confirmed yet" in chat.handle_message(talk.id, "yes")[0]
    assert "not confirmed yet" in chat.handle_message(talk.id, "yes")[0]  # no second booking

    # The TMS works again. The worker finishes the booking and tells the customer.
    db.execute("UPDATE tms_writes SET created_at = now() - interval '5 minutes'")
    worker.finish_pending()
    assert parcel()["changes"] == ["reattempt"]
    last = db.execute("SELECT text FROM timeline WHERE kind = 'bot' ORDER BY id DESC").fetchone()
    assert last["text"].startswith("Delivery rescheduled")


# What the LLM is allowed to see

def test_llm_never_sees_personal_details(talk, monkeypatch):
    seen = []
    monkeypatch.setattr(understand, "ask_llm", lambda text, question: (seen.append(text), (None, 0))[1])
    talk(
        "CUSTOMER_NOT_REACHABLE",
        "My name is Asha, why not call me on 98765 43210?",
        "Actually I moved, deliver to Flat 302 near SBI ATM",
        "Shanti Apartments, MG Road, 411021",
    )
    assert seen == ["My name is [NAME], why not call me on [PHONE]?"]


def test_an_error_goes_to_a_person(talk, monkeypatch):
    talk("CUSTOMER_NOT_REACHABLE")
    monkeypatch.setattr(understand, "read_with_rules", lambda text: 1 / 0)
    assert "forwarded to our support team" in chat.handle_message(talk.id, "hello there")[0]
    assert chat.load_chat(talk.id)["state"] == "NeedsOps"
