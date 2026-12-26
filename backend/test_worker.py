import pytest
from psycopg.types.json import Jsonb

import chat
import database
import fake_tms
import worker
from fake_tms import make_delivery


@pytest.fixture
def account_id(db):
    return database.save_account(db, "test-key")


def count(db, table):
    return db.execute(f"SELECT count(*) AS total FROM {table}").fetchone()["total"]


def get_chat(db, chat_id):
    return db.execute("SELECT * FROM conversations WHERE id = %s", (chat_id,)).fetchone()


def add_stuck_booking(db, chat_id, minutes_old=5, action="reattempt", data=None):
    """A change we saved, but never finished sending. As if our server crashed."""
    booking = {"date": "2026-12-26", "slot": "evening"}
    db.execute(
        """INSERT INTO tms_writes (conversation_id, action, data, key, created_at)
           VALUES (%s, %s, %s, 'key-1', now() - %s * interval '1 minute')""",
        (chat_id, action, Jsonb(booking if data is None else data), minutes_old),
    )


def get_write(db):
    return db.execute("SELECT * FROM tms_writes").fetchone()


# save_delivery

def test_saves_parcel_chat_and_event(db, account_id):
    worker.save_delivery(db, account_id, make_delivery("AWB1"))
    assert [count(db, t) for t in ("shipments", "conversations", "timeline")] == [1, 1, 1]


def test_same_delivery_twice_gives_one_chat(db, account_id):
    worker.save_delivery(db, account_id, make_delivery("AWB1"))
    assert worker.save_delivery(db, account_id, make_delivery("AWB1")) is None
    assert [count(db, t) for t in ("shipments", "conversations", "timeline")] == [1, 1, 1]


def test_saves_nothing_if_it_breaks_halfway(db, account_id):
    delivery = make_delivery("AWB1")
    delivery["reason_code"] = None  # the shipment is fine, but the chat is not
    with pytest.raises(Exception):
        worker.save_delivery(db, account_id, delivery)
    assert count(db, "shipments") == 0


def test_second_failure_ends_the_old_chat(db, account_id):
    old_id = worker.save_delivery(db, account_id, make_delivery("AWB1", "NDR1", day=20))
    add_stuck_booking(db, old_id)
    new_id = worker.save_delivery(db, account_id, make_delivery("AWB1", "NDR2", day=22))

    assert get_chat(db, old_id)["outcome"] == "failed_again"
    assert get_chat(db, new_id)["resolved_at"] is None

    # The old booking must never be sent now
    worker.finish_pending()
    assert get_write(db)["status"] == "failed"
    assert fake_tms.calls == []


def test_older_failure_does_not_replace_a_newer_chat(db, account_id):
    new_id = worker.save_delivery(db, account_id, make_delivery("AWB1", "NDR2", day=22))
    assert worker.save_delivery(db, account_id, make_delivery("AWB1", "NDR1", day=20)) is None
    assert get_chat(db, new_id)["resolved_at"] is None


def test_no_chat_for_someone_who_said_stop(db, account_id):
    db.execute("INSERT INTO opt_outs (account_id, phone) VALUES (%s, 'phone-1')", (account_id,))
    assert worker.save_delivery(db, account_id, make_delivery("AWB9", phone="phone-1")) is None
    assert count(db, "conversations") == 0


# sync_page

def test_reads_every_page_then_starts_again(db, account_id):
    assert worker.sync_page(account_id, "test-key", 1) == (2, 1)  # next page, new chats
    assert worker.sync_page(account_id, "test-key", 2) == (3, 1)
    assert worker.sync_page(account_id, "test-key", 3) == (1, 1)
    assert worker.sync_page(account_id, "test-key", 1) == (2, 0)  # nothing new
    assert count(db, "conversations") == 3


def test_bad_delivery_is_skipped_without_printing_the_phone(db, account_id, capsys):
    fake_tms.deliveries[0]["reason_code"] = None
    assert worker.sync_page(account_id, "test-key", 1) == (2, 0)  # we still move on
    printed = capsys.readouterr().out
    assert "Could not save a delivery" in printed
    assert "phone-AWB1" not in printed


# finish_pending

@pytest.fixture
def chat_id(db, account_id):
    return worker.save_delivery(db, account_id, make_delivery("AWB1"))


def test_crash_before_sending(db, chat_id):
    add_stuck_booking(db, chat_id)
    worker.finish_pending()
    assert get_write(db)["status"] == "done"
    assert get_write(db)["verified_at"] is not None
    assert fake_tms.used_keys == {"key-1"}  # the same key as before


def test_crash_after_the_tms_saved_it(db, chat_id):
    add_stuck_booking(db, chat_id)
    worker.finish_pending()
    db.execute("UPDATE tms_writes SET status = 'pending'")  # we crashed before noting it
    worker.finish_pending()
    assert get_write(db)["status"] == "done"
    assert fake_tms.shipments["AWB1"]["changes"] == ["reattempt"]  # booked once


def test_leaves_a_new_change_alone(db, chat_id):
    add_stuck_booking(db, chat_id, minutes_old=1)
    worker.finish_pending()
    assert fake_tms.calls == []


def test_goes_to_ops_after_three_failed_rounds(db, chat_id):
    add_stuck_booking(db, chat_id)
    for _ in range(3):
        assert get_write(db)["status"] == "pending"
        fake_tms.problems.extend(["500"] * 5)
        worker.finish_pending()
    assert get_write(db)["status"] == "failed"
    assert get_chat(db, chat_id)["state"] == "NeedsOps"
    assert get_chat(db, chat_id)["escalation_reason"] == "tms_not_verified"


def test_stop_is_never_given_up(db, chat_id):
    add_stuck_booking(db, chat_id, action="opt-out", data={})
    for _ in range(4):
        fake_tms.problems.extend(["500"] * 5)
        worker.finish_pending()
    worker.finish_pending()  # the TMS works again
    assert get_write(db)["status"] == "done"
    assert fake_tms.shipments["AWB1"]["opted_out"] is True


@pytest.mark.parametrize("action, data", [
    ("address", {"line1": "Flat 1", "landmark": "SBI ATM", "city": "Pune", "pincode": "411021"}),
    ("payment-mode", {}),
    ("rto", {"reason": "Not ordered"}),
])
def test_other_changes_are_finished_too(db, chat_id, action, data):
    add_stuck_booking(db, chat_id, action=action, data=data)
    worker.finish_pending()
    assert get_write(db)["status"] == "done"
    assert fake_tms.shipments["AWB1"]["changes"] == [action]


# run

class StopTest(BaseException):
    """Ends run(), which would otherwise go on forever."""


def run_rounds(monkeypatch, rounds):
    sleeps = []

    def sleep(seconds):
        if seconds == 60:  # the worker's own break between rounds
            sleeps.append(seconds)
            if len(sleeps) == rounds:
                raise StopTest()

    monkeypatch.setenv("TMS_KEY", "test-key")
    monkeypatch.setattr(worker.time, "sleep", sleep)
    with pytest.raises(StopTest):
        worker.run()


def test_run_remembers_the_page(db, monkeypatch, capsys):
    monkeypatch.setattr(worker, "PAGES_EACH_MINUTE", 2)
    run_rounds(monkeypatch, 2)
    pages = [call.split("&page=")[1].split("&")[0] for call in fake_tms.calls if "&page=" in call]
    assert pages == ["1", "2", "3"]
    assert "Read pages 1 to 2: 2 new chats" in capsys.readouterr().out


def test_run_continues_after_a_problem(db, monkeypatch):
    fake_tms.problems.extend(["500"] * 5)  # the whole first round fails
    run_rounds(monkeypatch, 2)
    assert count(db, "conversations") == 3


# Reminders and silent customers

def make_silent(db, minutes):
    db.execute("UPDATE conversations SET last_message_at = now() - %s * interval '1 minute'", (minutes,))


def bot_messages(db):
    return db.execute("SELECT count(*) AS total FROM timeline WHERE kind = 'bot'").fetchone()["total"]


def test_one_reminder_then_a_person(db, chat_id):
    worker.start_new_chats()
    worker.start_new_chats()
    assert bot_messages(db) == 1  # the first message is sent only once

    make_silent(db, 59)
    worker.follow_up()
    assert bot_messages(db) == 1  # too early

    make_silent(db, 61)
    worker.follow_up()
    assert bot_messages(db) == 2

    make_silent(db, 59)
    db.execute("UPDATE conversations SET reminder_sent_at = now() - interval '59 minutes'")
    worker.follow_up()
    assert get_chat(db, chat_id)["state"] == "Collecting"

    make_silent(db, 61)
    db.execute("UPDATE conversations SET reminder_sent_at = now() - interval '61 minutes'")
    worker.follow_up()
    worker.follow_up()
    assert bot_messages(db) == 2  # never a second reminder
    assert get_chat(db, chat_id)["state"] == "NeedsOps"
    assert get_chat(db, chat_id)["escalation_reason"] == "no_reply"
    assert fake_tms.shipments["AWB1"]["changes"] == []  # silence never returns a parcel


def test_never_writes_to_someone_who_opted_out_in_the_tms(db, chat_id):
    fake_tms.shipments["AWB1"]["opted_out"] = True  # they said STOP somewhere else
    worker.start_new_chats()
    worker.start_new_chats()
    make_silent(db, 500)
    worker.follow_up()
    assert bot_messages(db) == 0
    assert count(db, "opt_outs") == 1
    assert chat.load_chat(chat_id)["state"] == "OptedOut"


def test_one_bad_parcel_does_not_block_new_chats(db, account_id, chat_id):
    second = worker.save_delivery(db, account_id, make_delivery("AWB2"))
    del fake_tms.shipments["AWB2"]  # the TMS says 404 for this one
    worker.start_new_chats()
    assert bot_messages(db) == 1
    assert chat.load_chat(second)["first_contacted_at"] is None  # not lost, tried again later


def test_no_reminder_after_stop_or_takeover(db, account_id, chat_id):
    worker.start_new_chats()
    make_silent(db, 500)
    db.execute("UPDATE conversations SET human_takeover = TRUE")
    worker.follow_up()
    db.execute("UPDATE conversations SET human_takeover = FALSE")
    db.execute("INSERT INTO opt_outs (account_id, phone) VALUES (%s, 'phone-AWB1')", (account_id,))
    worker.follow_up()
    assert bot_messages(db) == 1
