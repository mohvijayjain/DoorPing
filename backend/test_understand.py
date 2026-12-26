import pytest

from understand import read_with_rules


@pytest.mark.parametrize("text, intent, day, slot", [
    ("Yes, correct", "confirm_yes", None, None),
    ("Haan sahi hai", "confirm_yes", None, None),
    ("wrong hai", "confirm_no", None, None),
    ("parso shaam ko bhej do", "reschedule", "day_after_tomorrow", "evening"),
    ("naalaikku kaalaila vaanga", "reschedule", "tomorrow", "morning"),
])
def test_clear_messages_do_not_need_the_llm(text, intent, day, slot):
    meaning, sure = read_with_rules(text)
    assert (meaning.intent, meaning.day, meaning.slot) == (intent, day, slot)
    assert sure is True


@pytest.mark.parametrize("text", [
    "not tomorrow evening",
    "kal ya parso shaam",             # two days
    "Yes but morning",
    "don't come tomorrow",
    "no problem",
    "Give me a discount",
    "tomorrow after 6",
])
def test_tricky_messages_go_to_the_llm(text):
    _, sure = read_with_rules(text)
    assert sure is False
