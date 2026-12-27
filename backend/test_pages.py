# The customer page and the ops console, with the fake TMS and no LLM.

import pytest
from fastapi.testclient import TestClient

import api
import chat
import database
import fake_tms
import ops
import worker
from fake_tms import make_delivery
from replies import BUTTONS, BUTTONS_FOR, DAY_NAMES, SLOT_NAMES, guess_language
from safety import is_stop
from understand import read_with_rules


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setenv("OPS_PASSWORD", "test-password")
    monkeypatch.setattr(ops.time, "sleep", lambda seconds: None)
    return TestClient(api.app, base_url="https://testserver")


@pytest.fixture
def ops_client(client):
    assert client.post("/api/ops/login", json={"password": "test-password"}).status_code == 200
    return client


@pytest.fixture
def chat_id(db):
    return new_chat(db)


def new_chat(db, awb="AWB1", reason="CUSTOMER_NOT_REACHABLE", language="en", phone=None):
    delivery = make_delivery(awb, phone=phone)
    delivery["reason_code"] = reason
    delivery["customer"]["preferred_language"] = language
    found = worker.save_delivery(db, database.save_account(db, "test-key"), delivery)
    chat.start_chat(found)
    return found


def say(client, chat_id, text):
    return client.post(f"/api/chats/{chat_id}/messages", json={"text": text}).json()


# ---------- Customer page ----------

def test_customer_books_with_the_buttons(client, chat_id):
    page = client.get(f"/api/chats/{chat_id}").json()
    assert [day["name"] for day in page["days"]] == ["Friday", "Saturday", "Monday"]  # never Sunday

    page = say(client, chat_id, "Monday evening")
    assert page["buttons"] == ["Yes, correct", "No, change it"]
    page = say(client, chat_id, page["buttons"][0])
    assert page["booked"] == {"day": "Monday, 28 December", "slot": "evening"}
    assert page["buttons"] == ["Yes, resolved", "Need more help"]

    page = say(client, chat_id, "Yes, resolved")
    assert page["buttons"] == [] and page["booked"]


def test_need_more_help_keeps_the_booking_and_opens_the_chat(client, chat_id):
    for text in ("Monday evening", "Yes, correct", "Need more help"):
        page = say(client, chat_id, text)
    assert page["buttons"] == ["Choose a day", "Change my address", "Talk to a person"]
    found = chat.load_chat(chat_id)
    assert (found["resolved_at"], found["outcome"]) == (None, "rescued")
    assert say(client, chat_id, "Choose a day")["days"]  # asks again, and forgets the old day


def test_customer_page_never_sends_the_phone_or_address(client, chat_id):
    text = client.get(f"/api/chats/{chat_id}").text
    found = chat.load_chat(chat_id)
    assert found["phone"] not in text and found["address"]["line1"] not in text


def test_stop_button(client, chat_id):
    page = say(client, chat_id, "STOP")
    assert page["stopped"] and page["buttons"] == [] and page["days"] == []


def test_wrong_link_and_bad_messages(client, chat_id):
    assert client.get("/api/chats/00000000-0000-0000-0000-000000000000").status_code == 404
    assert client.post(f"/api/chats/{chat_id}/messages", json={"text": ""}).status_code == 422
    assert client.post(f"/api/chats/{chat_id}/messages", json={"text": "a" * 501}).status_code == 422


@pytest.mark.parametrize("language", ["en", "hinglish", "hi", "ta"])
def test_every_button_is_understood_without_the_llm(language):
    for button in BUTTONS.values():
        meaning, sure = read_with_rules(button[language])
        assert sure and meaning.intent == button["intent"]
        assert guess_language(button[language], language) == language
        assert not is_stop(button[language])
    for day in DAY_NAMES[language]:
        for slot, name in SLOT_NAMES[language].items():
            meaning, sure = read_with_rules(f"{day} {name}")
            assert sure and meaning.day and meaning.slot == slot


@pytest.mark.parametrize("language", ["hinglish", "hi", "ta"])
def test_whole_booking_with_buttons_in_other_languages(client, db, language):
    chat_id = new_chat(db, language=language)
    page = client.get(f"/api/chats/{chat_id}").json()
    page = say(client, chat_id, f"{page['days'][-1]['name']} {page['slots'][2]}")
    page = say(client, chat_id, page["buttons"][0])
    assert page["booked"] and page["language"] == language
    assert fake_tms.shipments["AWB1"]["next_attempt"] == {"date": "2026-12-28", "slot": "evening"}


def test_every_group_of_buttons_exists():
    assert all(name in BUTTONS for names in BUTTONS_FOR.values() for name in names)


# ---------- Ops console ----------

def test_console_is_locked_without_the_password(client, chat_id):
    actions = [("GET", "/chats"), ("GET", f"/chats/{chat_id}"), ("GET", "/report")]
    actions += [("POST", f"/chats/{chat_id}/{name}") for name in ("takeover", "messages", "release", "resolve")]
    for method, path in actions:
        assert client.request(method, "/api/ops" + path, json={"text": "hi"}).status_code == 401
    assert client.post("/api/ops/login", json={"password": "wrong"}).status_code == 401
    client.cookies.set("session", "made-up")
    assert client.get("/api/ops/chats").status_code == 401


def test_the_console_can_be_opened_for_a_demo(client, monkeypatch):
    assert client.get("/api/ops/chats").status_code == 401
    monkeypatch.setenv("OPS_OPEN", "true")
    assert client.get("/api/ops/chats").status_code == 200


def test_no_password_set_means_nobody_can_sign_in(client, monkeypatch):
    monkeypatch.delenv("OPS_PASSWORD")
    assert client.post("/api/ops/login", json={"password": ""}).status_code == 401


def test_list_filters_and_order(ops_client, db, chat_id):
    second = new_chat(db, "AWB2")
    say(ops_client, second, "Talk to a person")
    page = ops_client.get("/api/ops/chats").json()
    assert [item["awb"] for item in page["chats"]] == ["AWB2", "AWB1"]  # most urgent first
    assert page["counts"] == {"attention": 1, "talking": 0, "waiting": 1, "silent": 0, "resolved": 0}
    assert page["chats"][0]["priority"] == "High"
    assert page["chats"][0]["next"]["name"] == "Critical"
    assert page["chats"][1]["next"]["name"] == "Reminder"

    assert ops_client.get("/api/ops/chats?status=waiting").json()["found"] == 1
    assert ops_client.get("/api/ops/chats?search=awb2").json()["found"] == 1
    assert ops_client.get("/api/ops/chats?brand=nobody").json()["found"] == 0


def test_silent_customers_are_not_urgent(ops_client, db):
    silent = new_chat(db, "AWB1")
    db.execute("UPDATE conversations SET state = 'NeedsOps', escalation_reason = 'no_reply', needs_ops_at = now()")
    say(ops_client, new_chat(db, "AWB2"), "Talk to a person")

    page = ops_client.get("/api/ops/chats").json()
    assert [item["status"] for item in page["chats"]] == ["attention", "silent"]
    assert page["chats"][1]["priority"] != "High" and page["chats"][1]["next"] is None
    assert "No reply after the reminder" in page["chats"][1]["reasons"]

    # As soon as they answer, they are a normal chat again
    say(ops_client, silent, "Monday evening")
    found = ops_client.get(f"/api/ops/chats/{silent}").json()
    assert found["status"] == "talking" and "No reply after the reminder" not in found["reasons"]


def test_person_takes_over_and_gives_back(ops_client, chat_id):
    url = f"/api/ops/chats/{chat_id}"
    assert ops_client.post(url + "/messages", json={"text": "Hello"}).status_code == 409  # not taken over yet

    ops_client.post(url + "/takeover")
    ops_client.post(url + "/messages", json={"text": "Hello, this is Asha"})
    page = say(ops_client, chat_id, "tomorrow evening")
    assert [message["kind"] for message in page["messages"]] == ["bot", "ops", "customer"]  # the bot is silent

    ops_client.post(url + "/release")
    page = say(ops_client, chat_id, "tomorrow evening")
    assert page["buttons"] == ["Yes, correct", "No, change it"]


def test_person_cannot_message_someone_who_said_stop(ops_client, chat_id):
    say(ops_client, chat_id, "STOP")
    url = f"/api/ops/chats/{chat_id}"
    ops_client.post(url + "/takeover")
    assert ops_client.post(url + "/messages", json={"text": "Please come back"}).status_code == 409
    before = ops_client.get(url).json()["events"]
    after = ops_client.post(url + "/release").json()["events"]
    assert [event["kind"] for event in after[len(before):]] == ["tms"]  # the bot says nothing either


def test_resolved_by_a_person_is_not_a_rescue(ops_client, chat_id):
    found = ops_client.post(f"/api/ops/chats/{chat_id}/resolve").json()
    assert found["status"] == "resolved"
    report = ops_client.get("/api/ops/report").json()
    assert report["resolved"] == 1 and sum(day["rescued"] for day in report["days"]) == 0


def test_every_state_has_a_summary(ops_client, db):
    texts = {
        "AWB1": (["Monday evening"], "wants delivery on Monday, 28 December, evening. Waiting for a yes."),
        "AWB2": (["Monday evening", "Yes, correct"], "Delivery is booked for Monday, 28 December, evening."),
        "AWB3": (["Talk to a person"], "asked to speak to a person"),
        "AWB4": (["STOP"], "said STOP"),
        "AWB5": ([], "has not replied yet"),
        "AWB6": (["Return it", "Yes, correct"], "confirmed a return"),
    }
    for awb, (messages, expected) in texts.items():
        fake_tms.shipments.setdefault(awb, dict(fake_tms.shipments["AWB1"], awb=awb, changes=[]))
        found = new_chat(db, awb)
        for message in messages:
            say(ops_client, found, message)
        assert expected in ops_client.get(f"/api/ops/chats/{found}").json()["summary"]


# ---------- Reports ----------

def test_empty_report(ops_client):
    report = ops_client.get("/api/ops/report").json()
    assert report["medianMinutes"] is None and report["costPerRescue"] is None
    assert len(report["days"]) == 7


def test_small_rates_are_not_shown_as_zero():
    from report import percent
    assert percent(9, 2007) == 0.4
    assert (percent(1, 3), percent(0, 5), percent(0, 0)) == (33, 0, 0)


def test_report_and_list_count_the_same_resolved_chats(ops_client, db):
    new_chat(db, "AWB1")
    db.execute("UPDATE conversations SET state = 'OptedOut', outcome = 'opted_out', resolved_at = now(), first_contacted_at = NULL")
    listed = ops_client.get("/api/ops/chats").json()["counts"]["resolved"]
    assert ops_client.get("/api/ops/report").json()["resolved"] == listed == 1


def test_report_counts_real_chats(ops_client, db, monkeypatch):
    # The database uses the real clock, so the report must too
    from datetime import datetime
    import rules
    first, second = new_chat(db, "AWB1"), new_chat(db, "AWB2", "CUSTOMER_REFUSED")
    for text in ("Monday evening", "Yes, correct"):
        say(ops_client, first, text)
    monkeypatch.setattr(rules, "now_in_india", lambda: datetime.now(rules.INDIA))

    report = ops_client.get("/api/ops/report").json()
    assert (report["failures"], report["replied"]) == (2, 1)
    assert report["days"][-1]["contacted"] == 2 and report["days"][-1]["rescued"] == 1
    assert report["outcomes"][0] == {"name": "New delivery date", "count": 1}
    assert report["reasons"] == [
        {"code": "CUSTOMER_NOT_REACHABLE", "rescueRate": 100},
        {"code": "CUSTOMER_REFUSED", "rescueRate": 0},
    ]
