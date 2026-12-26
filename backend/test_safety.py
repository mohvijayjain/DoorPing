import pytest

from safety import hide_email, hide_personal_details, hide_phone, hide_pincode, is_stop


@pytest.mark.parametrize("text", ["STOP", "stop", " Stop. ", "STOP!!", '"STOP"', "स्टॉप"])
def test_stop(text):
    assert is_stop(text) is True


@pytest.mark.parametrize("text", [
    "You people are useless idiots, stop wasting my time",  # angry, not an opt-out
    "stop bhejna band karo",  # an opt-out, but the LLM decides on sentences
    "Bus stop ke paas",       # part of an address
    "",
])
def test_not_a_plain_stop(text):
    assert is_stop(text) is False


@pytest.mark.parametrize("text, expected", [
    ("Call me on 9876543210, come tomorrow evening", "Call me on [PHONE], come tomorrow evening"),
    ("+91 98765-43210", "[PHONE]"),
    ("98765 43210 pe call karo", "[PHONE] pe call karo"),
    ("मेरा नंबर ९८७६५४३२१० है", "मेरा नंबर [PHONE] है"),
    ("Sorry, 411021 hai", "Sorry, [PINCODE] hai"),
    ("pin 560 038", "pin [PINCODE]"),
    ("pincode 41102", "pincode [PINCODE]"),           # one digit missing
    ("987654321 is my number", "[PINCODE] is my number"),  # wrong label, but still hidden
    ("mail asha@example.com", "mail [EMAIL]"),
    ("UPI asha@okbank", "UPI [EMAIL]"),
])
def test_hides_personal_details(text, expected):
    assert hide_personal_details(text) == expected


@pytest.mark.parametrize("text", [
    "Come on 26 December after 5 pm",
    "26-12-2026 ko bhej do",
    "Give me 20% discount and I will accept it",
    "parso shaam ko bhej do",
])
def test_keeps_what_the_llm_needs(text):
    assert hide_personal_details(text) == text


def test_each_function_hides_only_its_own_type():
    text = "9876543210 asha@example.com 411021"
    assert hide_phone(text) == "[PHONE] asha@example.com 411021"
    assert hide_email(text) == "9876543210 [EMAIL] 411021"
    assert hide_pincode(text) == "9876543210 asha@example.com [PINCODE]"
    assert hide_personal_details(text) == "[PHONE] [EMAIL] [PINCODE]"
