# The rules for days, slots and addresses. Plain Python, no LLM.

import re
import unicodedata
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")
SUNDAY = 6
DAYS_AHEAD = 3  # the TMS takes bookings from today up to 3 days ahead

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
SLOTS = ["morning", "afternoon", "evening"]

# When each slot starts. The client didn't give us hours, so this is our guess.
SLOT_STARTS = {"morning": 9, "afternoon": 12, "evening": 16}


def now_in_india():
    return datetime.now(INDIA)


# ---------- Days and slots ----------

def find_date(day, day_number, today):
    """Turn a word like "tomorrow" or "friday", or a number like 28, into a date."""
    simple = {"today": 0, "tomorrow": 1, "day_after_tomorrow": 2, "in_3_days": 3}
    if day in simple:
        return today + timedelta(days=simple[day])

    # Look for the next date with this weekday or this number
    for days in range(0, 31):
        date = today + timedelta(days=days)
        if day in WEEKDAYS and date.weekday() == WEEKDAYS.index(day):
            return date
        if day_number and date.day == day_number:
            return date
    return None


def date_problem(date, slot, now):
    """Return why we can't deliver then, or None if it's fine."""
    today = now.date()
    if date < today or date > today + timedelta(days=DAYS_AHEAD):
        return "too_far"
    if date.weekday() == SUNDAY:
        return "sunday"
    if date == today:
        # Is there still a slot today that has not started?
        last_start = SLOT_STARTS[slot] if slot else SLOT_STARTS["evening"]
        if now.hour >= last_start:
            return "too_late"
    return None


def nearest_good_date(wanted, slot, now):
    """The allowed date closest to the one the customer wanted."""
    dates = [now.date() + timedelta(days=days) for days in range(DAYS_AHEAD + 1)]
    good_dates = [date for date in dates if date_problem(date, slot, now) is None]
    # If two are equally close, take the later one
    return min(good_dates, key=lambda date: (abs(date - wanted), wanted > date))


# ---------- Addresses ----------

ADDRESS_WORDS = (
    r"flat|flat no|house no|plot|apartments?|apts?|sector|colony|nagar|road|rd|street|lane|gali|"
    r"cross|floor|block [a-z]|phase|society|building|bldg|tower|villa|village|layout|enclave|"
    r"residency|marg|chowk|bazaar|extension|"
    r"फ्लैट|मकान|प्लॉट|सेक्टर|कॉलोनी|नगर|रोड|सड़क|गली|अपार्टमेंट|मंज़िल|मंजिल|"
    r"ஃபிளாட்|பிளாட்|வீட்டு எண்|தெரு|சாலை|நகர்|காலனி|மாடி"
)
# An address word, "House 14", or a code like B-17
ADDRESS_CLUE = re.compile(
    rf"(?<!\w)(?:{ADDRESS_WORDS})(?!\w)|(?<!\w)(?:house|ghar|door|room)\s*(?:no|number)?\s*\d|(?<!\w)[a-z]-?\d+(?!\w)",
    re.IGNORECASE,
)

LANDMARK_BEFORE = re.compile(  # "near SBI ATM"
    r"(?<!\w)(?:landmark|near(?:by)?|opposite|opp|behind|beside|next to|close to)\s+(?:is |the |to )*(.+)$",
    re.IGNORECASE,
)
LANDMARK_AFTER = re.compile(  # "SBI ATM ke paas"
    r"^(.+?)\s+(?:ke (?:paas|pass|saamne|samne|peeche|piche|bagal)|"
    r"के (?:पास|सामने|पीछे|बगल)|அருகில்|அருகே|எதிரில்|பக்கத்தில்|பின்னால்)(?=\s|$)",
    re.IGNORECASE,
)

PIN_WORD = r"(?:pin\s*code|pin|पिन\s*कोड|पिन|பின்\s*கோடு|பின்)"

# Words before the address that are not part of it
INTRO = re.compile(
    r"^(?:(?:and|so|no|sorry|please|it|its|it's|is|my|the|new|full|correct|right|address|deliver|to|at|"
    r"mera|naya|sahi|pata|hai|yeh|ye|मेरा|नया|सही|पता|है|यह|என்|புதிய|சரியான|முகவரி)\s+)+",
    re.IGNORECASE,
)


# Parts that talk about the address, or about something else
NOT_ADDRESS = re.compile(
    r"missing|wrong|incorrect|galat|call|phone|mobile|contact|deliver|tomorrow|kal |गलत|फ़ोन|फोन|தவறு|போன்",
    re.IGNORECASE,
)


def use_normal_digits(text):
    """Turn Hindi and Tamil digits into 0 to 9."""
    return "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text)


def find_pincode(text):
    """Return the pincode the customer wrote, even if it has the wrong number of digits."""
    text = re.sub(r"\+?\d(?:[ -]?\d){9,}", " ", use_normal_digits(text))  # not a phone number

    after_word = re.search(PIN_WORD + r"\D{0,5}(\d[\d ]*\d)", text, re.IGNORECASE)
    if after_word:
        return after_word.group(1).replace(" ", "")

    numbers = re.findall(r"(?<!\d)(\d{3} \d{3}|\d{5,9})(?!\d)", text)
    return numbers[-1].replace(" ", "") if numbers else None


def looks_like_address(text):
    """Could this message contain an address? Then the LLM must not see it."""
    return bool(ADDRESS_CLUE.search(text)) or find_pincode(text) is not None


def read_address(text):
    """Find the parts of an address. Return only the parts we are sure about."""
    found = {}
    text = use_normal_digits(text)

    pincode = find_pincode(text)
    if pincode:
        found["pincode"] = pincode

    # Take out phone numbers and the pincode, then cut the rest at commas and full stops
    text = re.sub(r"\+?\d(?:[ -]?\d){9,}", " ", text)
    text = re.sub(PIN_WORD + r"\D{0,5}\d[\d ]*\d", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"(?<!\d)(\d{3} \d{3}|\d{5,9})(?!\d)", " ", text)
    text = re.sub(r"\b(no|opp|dr|st)\.", r"\1 ", text, flags=re.IGNORECASE)
    text = re.sub(r"landmark\s*[:\-]", "landmark ", text, flags=re.IGNORECASE)

    street_parts = []
    for part in re.split(r"[,.।:;\n]", text):
        part = " ".join(part.split())

        before = LANDMARK_BEFORE.search(part)
        after = LANDMARK_AFTER.search(part)
        if before:
            found["landmark"] = clean_end(before.group(1))
            part = part[: before.start()].strip()  # "Flat 5 near SBI ATM" keeps "Flat 5"
        elif after:
            found["landmark"] = clean_end(after.group(1))
            part = ""

        # The street starts at the first part that has an address clue
        part = INTRO.sub("", part + " ").strip()
        if part and not NOT_ADDRESS.search(part) and (street_parts or ADDRESS_CLUE.search(part)):
            street_parts.append(clean_end(part))

    if street_parts:
        found["line1"] = ", ".join(street_parts)
    return found


def clean_end(text):
    """Remove small words left at the end, like "hai"."""
    return re.sub(r"\s+(?:hai|h|है|and|aur|और|please)$", "", text.strip(" -"), flags=re.IGNORECASE)
