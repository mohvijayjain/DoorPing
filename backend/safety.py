# Safety checks on every customer message, before the LLM sees it.

import re

# "Stop" in English, Hindi and Tamil letters, and the word used in emails
STOP_WORDS = {"stop", "unsubscribe", "स्टॉप", "ஸ்டாப்"}


def is_stop(text):
    """Is the whole message just STOP?

    "Stop wasting my time" is an angry customer, not an opt-out,
    so we never search for the word inside a longer message.
    """
    return text.strip(" \n.!'\"").lower() in STOP_WORDS


def hide_email(text):
    """Cover anything with @ in the middle: an email or a UPI ID."""
    return re.sub(r"\S+@\S+", "[EMAIL]", text)


def hide_phone(text):
    """Cover 10 digits or more, even if written like +91 98765-43210."""
    return re.sub(r"\+?\d(?:[ -]?\d){9,}", "[PHONE]", text)


def hide_pincode(text):
    """Cover 5 to 9 digits, because people miss a digit or add one."""
    text = re.sub(r"(?<!\d)\d{5,9}(?!\d)", "[PINCODE]", text)

    # A pincode written with a space, like 560 038
    return re.sub(r"(?<!\d)\d{3} \d{3}(?!\d)", "[PINCODE]", text)


def hide_name(text, name):
    """Cover the customer's own name. We know it from the TMS."""
    for word in (name or "").split():
        if len(word) > 2:
            text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", "[NAME]", text, flags=re.IGNORECASE)
    return text


def hide_personal_details(text, name=None):
    """Cover everything the LLM must not see. Always call this one."""
    text = hide_name(text, name)
    text = hide_email(text)
    text = hide_phone(text)  # before pincodes, or part of a phone number looks like one
    text = hide_pincode(text)
    return text
