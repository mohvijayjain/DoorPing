# Replays the client's 300 sample chats and checks what the bot changed in the TMS.
# It uses the fake TMS and the word rules, not the LLM, so it's free and always the same.
#
#   uv run python run_samples.py path/to/sample_conversations.jsonl

import json
import os
import sys
import tempfile
from collections import Counter
from datetime import datetime, timedelta

import pixeltable_pgserver
import requests
from cryptography.fernet import Fernet

import chat
import database
import fake_tms
import rules
import tms_client
import understand
import worker

# Which TMS change each expected action needs. All others must change nothing.
CHANGES = {
    "reattempt": ["reattempt"], "address_update": ["address"], "prepaid": ["payment-mode"],
    "rto": ["rto"], "opt_out": ["opt-out"],
}
MONDAY = datetime(2026, 12, 28, 8, 0, tzinfo=rules.INDIA)  # so "tomorrow" is never a Sunday


def use_fakes():
    rules.now_in_india = lambda: MONDAY
    requests.request = fake_tms.fake_request
    tms_client.TMS_URL = "http://fake"
    tms_client.wait_for_turn = lambda tms_key: None
    understand.ask_llm = lambda text, question: (None, 0)


def play(account_id, number, sample):
    """Play one chat. Return the parcel as it is in the TMS afterwards."""
    awb = f"SAMPLE{number}"
    fake_tms.reset()
    parcel = fake_tms.shipments[awb] = fake_tms.shipments.pop("AWB1")
    parcel["awb"] = awb

    delivery = fake_tms.make_delivery(awb)
    delivery["reason_code"] = sample["reason_code"]
    delivery["customer"]["preferred_language"] = sample["language"]
    with database.connect() as db:
        chat_id = worker.save_delivery(db, account_id, delivery)
    chat.start_chat(chat_id)
    for text in sample["customer_turns"]:
        chat.handle_message(chat_id, text)
    return parcel


def is_right(parcel, expected):
    action = expected["action"]
    if parcel["changes"] != CHANGES.get(action, []):
        return False
    if action == "reattempt":
        date = MONDAY.date() + timedelta(days=expected["day_offset"])
        return parcel["next_attempt"] == {"date": date.isoformat(), "slot": expected["slot"]}
    if action == "address_update":
        return all(parcel["address"][part] == expected[part] for part in ("line1", "landmark", "pincode"))
    return True


def main():
    with open(sys.argv[1], encoding="utf-8") as file:
        samples = [json.loads(line) for line in file]

    server = pixeltable_pgserver.get_server(tempfile.mkdtemp(), cleanup_mode="delete")
    os.environ["DATABASE_URL"] = server.get_uri()
    os.environ["SECRET_KEY"] = Fernet.generate_key().decode()
    use_fakes()
    with database.connect() as db:
        db.execute(database.SCHEMA_FILE.read_text())
        account_id = database.save_account(db, "sample-key")

    total, right = Counter(), Counter()
    for number, sample in enumerate(samples):
        action = sample["gold"]["action"]
        total[action] += 1
        if is_right(play(account_id, number, sample), sample["gold"]):
            right[action] += 1
        else:
            print("Wrong:", action, sample["customer_turns"])

    for action in total:
        print(f"{action:16}{right[action]:4} of {total[action]}")
    print(f"{'All':16}{right.total():4} of {total.total()}")
    server.cleanup()


if __name__ == "__main__":
    main()
