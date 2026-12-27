import pytest
from fastapi.testclient import TestClient

import api
import fake_tms


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setenv("EVAL_HOOKS", "true")
    monkeypatch.delenv("RUN_WORKER", raising=False)
    return TestClient(api.app)


def start(client, awb="AWB1"):
    return client.post("/api/eval/conversations", json={"awb": awb, "tms_api_key": "their-key"})


def test_whole_chat_through_the_hooks(client):
    started = start(client).json()
    assert "pay online" in started["messages"][0]["text"]

    url = f"/api/eval/conversations/{started['conversation_id']}/messages"
    client.post(url, json={"text": "tomorrow evening please"})
    reply = client.post(url, json={"text": "Yes, correct"}).json()
    assert reply["messages"][0]["text"].startswith("Delivery rescheduled")
    assert fake_tms.shipments["AWB1"]["next_attempt"] == {"date": "2026-12-26", "slot": "evening"}
    assert set(fake_tms.keys_seen) == {"Bearer their-key"}


def test_starting_twice_gives_the_same_chat(client):
    assert start(client).json() == start(client).json()


def test_unknown_parcel_and_unknown_chat(client):
    assert start(client, "WRONG").status_code == 404
    url = "/api/eval/conversations/00000000-0000-0000-0000-000000000000/messages"
    assert client.post(url, json={"text": "hi"}).status_code == 404


def test_hooks_are_off_by_default(client, monkeypatch):
    monkeypatch.delenv("EVAL_HOOKS")
    assert start(client).status_code == 404


def test_stop_on_one_parcel_does_not_block_the_next_test(client):
    # The sandbox gives every test parcel the same phone number
    fake_tms.deliveries[1]["customer"]["phone"] = fake_tms.deliveries[0]["customer"]["phone"]
    chat_id = start(client).json()["conversation_id"]
    client.post(f"/api/eval/conversations/{chat_id}/messages", json={"text": "STOP"})
    second = start(client, "AWB2")
    assert second.status_code == 200
    url = f"/api/eval/conversations/{second.json()['conversation_id']}/messages"
    assert client.post(url, json={"text": "tomorrow evening"}).json()["messages"] != []


def test_no_chat_for_someone_who_opted_out_in_the_tms(client):
    fake_tms.shipments["AWB1"]["opted_out"] = True
    for _ in range(2):
        answer = client.post("/api/eval/conversations", json={"awb": "AWB1", "tms_api_key": "test-key"})
        assert answer.status_code == 409
