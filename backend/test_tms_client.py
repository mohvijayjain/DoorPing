# Run all tests with:  uv run pytest

import pytest
import requests

import fake_tms
import rate_limit
import tms_client

KEY = "test-key"


class FakeClock:
    """A pretend clock, so waiting takes no real time."""

    def __init__(self):
        self.now = 0
        self.waits = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.waits.append(seconds)
        self.now += seconds


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """Before every test: use the fake TMS and the fake clock."""
    fake_tms.reset()
    rate_limit.call_times.clear()
    clock = FakeClock()
    monkeypatch.setattr(tms_client, "TMS_URL", "http://fake")
    monkeypatch.setattr(requests, "request", fake_tms.fake_request)
    monkeypatch.setattr(tms_client, "time", clock)
    monkeypatch.setattr(rate_limit, "time", clock)
    return clock


# Retries

def test_tries_again_after_errors(clock):
    fake_tms.problems.extend(["500", "500"])
    assert tms_client.get_shipment(KEY, "AWB1")["awb"] == "AWB1"
    assert clock.waits == [1, 2]


def test_waits_as_long_as_the_tms_asks(clock):
    fake_tms.problems.append("too many calls")
    tms_client.get_shipment(KEY, "AWB1")
    assert clock.waits == [7]


def test_gives_up_after_five_tries():
    fake_tms.problems.extend(["500"] * 5)
    with pytest.raises(RuntimeError):
        tms_client.get_shipment(KEY, "AWB1")
    assert len(fake_tms.calls) == 5


def test_does_not_retry_a_wrong_tracking_number():
    with pytest.raises(requests.HTTPError):
        tms_client.get_shipment(KEY, "WRONG")
    assert len(fake_tms.calls) == 1


def test_each_account_uses_its_own_key():
    tms_client.get_shipment("key-A", "AWB1")
    tms_client.get_shipment("key-B", "AWB1")
    assert fake_tms.keys_seen == ["Bearer key-A", "Bearer key-B"]


# Rate limit and pages

def test_never_more_than_28_calls_in_a_minute(clock):
    for _ in range(28):
        tms_client.get_shipment(KEY, "AWB1")
    assert clock.now == 0  # the first 28 go straight through

    tms_client.get_shipment(KEY, "AWB1")
    assert clock.now > 60  # number 29 has to wait


def test_reads_every_page():
    deliveries = tms_client.get_failed_deliveries(KEY)
    assert [d["awb"] for d in deliveries] == ["AWB1", "AWB2", "AWB3"]


# Safe booking

def test_lost_reply_books_only_once():
    # First call reads the shipment. The second one books, and its reply is lost.
    fake_tms.problems.extend([None, "lost reply"])
    assert tms_client.book_delivery(KEY, "AWB1", "2026-12-26", "evening", "key-1") is True
    assert fake_tms.shipments["AWB1"]["changes"] == ["reattempt"]


def test_every_reply_lost_still_books_only_once():
    fake_tms.problems.extend([None] + ["lost reply"] * 5)
    assert tms_client.book_delivery(KEY, "AWB1", "2026-12-26", "evening", "key-1") is True
    assert fake_tms.shipments["AWB1"]["changes"] == ["reattempt"]


def test_same_booking_is_not_sent_again():
    tms_client.book_delivery(KEY, "AWB1", "2026-12-26", "evening", "key-1")
    assert tms_client.book_delivery(KEY, "AWB1", "2026-12-26", "evening", "key-2") is True
    assert fake_tms.shipments["AWB1"]["changes"] == ["reattempt"]


def test_customer_changes_their_mind():
    tms_client.book_delivery(KEY, "AWB1", "2026-12-26", "evening", "key-1")
    assert tms_client.book_delivery(KEY, "AWB1", "2026-12-25", "morning", "key-2") is True
    assert fake_tms.shipments["AWB1"]["next_attempt"] == {"date": "2026-12-25", "slot": "morning"}


def test_old_key_is_not_reported_as_booked():
    tms_client.book_delivery(KEY, "AWB1", "2026-12-26", "evening", "key-1")
    assert tms_client.book_delivery(KEY, "AWB1", "2026-12-25", "morning", "key-1") is False


# The other actions. Each one loses its reply, and must still be saved only once.

def test_update_address():
    fake_tms.problems.extend([None, "lost reply"])
    assert tms_client.update_address(KEY, "AWB1", "Flat 302", "SBI ATM", "Pune", "411021", "key-1") is True
    assert fake_tms.shipments["AWB1"]["changes"] == ["address"]
    assert fake_tms.shipments["AWB1"]["address"]["pincode"] == "411021"


def test_switch_to_prepaid():
    fake_tms.problems.extend([None, "lost reply"])
    assert tms_client.switch_to_prepaid(KEY, "AWB1", "key-1") is True
    assert fake_tms.shipments["AWB1"]["changes"] == ["payment-mode"]


def test_return_to_seller():
    fake_tms.problems.extend([None, "lost reply"])
    assert tms_client.return_to_seller(KEY, "AWB1", "Not ordered", "key-1") is True
    assert fake_tms.shipments["AWB1"]["changes"] == ["rto"]


def test_opt_out():
    fake_tms.problems.extend([None, "lost reply"])
    assert tms_client.opt_out(KEY, "AWB1", "key-1") is True
    assert fake_tms.shipments["AWB1"]["changes"] == ["opt-out"]


# Pincodes

def test_pincode_check():
    assert tms_client.can_deliver_to(KEY, "411021") is True
    assert tms_client.can_deliver_to(KEY, "999999") is False


def test_short_pincode_is_rejected_without_asking_the_tms():
    assert tms_client.can_deliver_to(KEY, "80001") is False
    assert fake_tms.calls == []


def test_pincode_is_never_printed(capsys):
    fake_tms.problems.append("500")
    tms_client.can_deliver_to(KEY, "411021")
    assert "411021" not in capsys.readouterr().out
