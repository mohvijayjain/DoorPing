from datetime import date, datetime

import pytest

import rules

FRIDAY = datetime(2026, 12, 25, 10, 0, tzinfo=rules.INDIA)  # the 27th is a Sunday


@pytest.mark.parametrize("day, number, expected", [
    ("tomorrow", None, date(2026, 12, 26)),
    ("day_after_tomorrow", None, date(2026, 12, 27)),
    ("monday", None, date(2026, 12, 28)),
    ("friday", None, date(2026, 12, 25)),
    (None, 28, date(2026, 12, 28)),
    (None, 2, date(2027, 1, 2)),
    (None, None, None),
])
def test_find_date(day, number, expected):
    assert rules.find_date(day, number, FRIDAY.date()) == expected


@pytest.mark.parametrize("day, slot, problem", [
    (26, "morning", None),
    (28, None, None),
    (27, "morning", "sunday"),
    (29, "morning", "too_far"),
    (24, "morning", "too_far"),
    (25, "morning", "too_late"),   # it's already 10 am
    (25, "evening", None),
])
def test_date_problem(day, slot, problem):
    assert rules.date_problem(date(2026, 12, day), slot, FRIDAY) == problem


def test_nearest_good_date():
    # Sunday is asked for. Saturday and Monday are equally close, so take Monday.
    assert rules.nearest_good_date(date(2026, 12, 27), "evening", FRIDAY) == date(2026, 12, 28)
    assert rules.nearest_good_date(date(2027, 1, 5), "evening", FRIDAY) == date(2026, 12, 28)
    assert rules.nearest_good_date(date(2026, 12, 25), "morning", FRIDAY) == date(2026, 12, 26)


FULL = {"line1": "Flat 302, Shanti Apartments, Sector 21", "landmark": "SBI ATM", "pincode": "560038"}


@pytest.mark.parametrize("text", [
    "The address is wrong. It is Flat 302, Shanti Apartments, Sector 21, near SBI ATM, pincode 560038",
    "Address galat hai. Flat 302, Shanti Apartments, Sector 21, SBI ATM ke paas, pin 560038 hai",
    "पता गलत है। Flat 302, Shanti Apartments, Sector 21, SBI ATM के पास, पिनकोड ५६००३८",
    "முகவரி தவறு. Flat 302, Shanti Apartments, Sector 21, SBI ATM அருகில், பின்கோடு 560038",
    "My new address is Flat 302, Shanti Apartments, Sector 21. Landmark: SBI ATM. 560 038",
    "House no is missing. Full address: Flat 302, Shanti Apartments, Sector 21, landmark SBI ATM, 560038",
    "Flat 302, Shanti Apartments, Sector 21 near the SBI ATM, 560038. Call me on 98765 43210",
])
def test_reads_a_full_address(text):
    assert rules.read_address(text) == FULL


def test_reads_only_what_is_there():
    assert rules.read_address("Sorry, 411021 hai") == {"pincode": "411021"}
    assert rules.read_address("near Hanuman temple") == {"landmark": "Hanuman temple"}
    assert rules.read_address("pincode 41102") == {"pincode": "41102"}  # wrong, and we notice later
    assert rules.read_address("Yes, correct") == {}


@pytest.mark.parametrize("text", ["B-17, Green Park", "House no 14", "It is on MG Road", "400021"])
def test_looks_like_address(text):
    assert rules.looks_like_address(text) is True


@pytest.mark.parametrize("text", [
    "Main ghar pe nahi tha, parso subah theek hai",
    "Nobody was in the house. Come on 28 December at 5 pm",
    "Call me on 9876543210",
    "I never ordered this. Cancel it.",
])
def test_not_an_address(text):
    assert rules.looks_like_address(text) is False
