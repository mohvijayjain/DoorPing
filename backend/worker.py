# The worker. Every minute it:
#   1. finishes TMS changes that got stuck
#   2. sends the one reminder, and passes silent customers to the ops team
#   3. sends the first message in new chats
#   4. copies new failed deliveries from the TMS into our database
#
# Run it with:  uv run worker.py

import os
import time

from psycopg.types.json import Jsonb

import chat
import tms_client
from database import connect, get_tms_key, save_account

# The TMS gives us 28 calls a minute. The worker uses at most 18 of them:
# 4 pages, 8 new chats (1 call each) and 2 stuck changes (3 calls each).
# The other 10 are left for live chats.
PAGES_EACH_MINUTE = 4
NEW_CHATS_EACH_MINUTE = 8
STUCK_EACH_MINUTE = 2
MAX_TRIES = 3

# How long a customer can be silent, in minutes
REMINDER_AFTER = int(os.getenv("REMINDER_AFTER_MINUTES", "60"))
ESCALATE_AFTER = int(os.getenv("ESCALATE_AFTER_MINUTES", "120"))


def add_event(db, conversation_id, text):
    db.execute(
        "INSERT INTO timeline (conversation_id, kind, text) VALUES (%s, 'tms', %s)",
        (conversation_id, text),
    )


def save_delivery(db, account_id, delivery, check_phone=True):
    """Save one failed delivery. Return the new chat's id, or None if no chat is needed."""
    customer = delivery["customer"]

    # All or nothing: a crash in the middle saves none of it
    with db.transaction():
        shipment = db.execute(
            """INSERT INTO shipments (account_id, awb, brand, payment_mode, cod_amount,
                                      customer_name, phone, language, address)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (account_id, awb) DO UPDATE
                   SET payment_mode = EXCLUDED.payment_mode, address = EXCLUDED.address
               RETURNING id, opted_out""",
            (
                account_id, delivery["awb"], delivery["brand"],
                delivery["payment_mode"], delivery["cod_amount"],
                customer["name"], customer["phone"], customer["preferred_language"],
                Jsonb(delivery["address"]),
            ),
        ).fetchone()

        # Never contact someone who said STOP
        said_stop = db.execute(
            "SELECT 1 FROM opt_outs WHERE account_id = %s AND phone = %s",
            (account_id, customer["phone"]),
        ).fetchone()
        if shipment["opted_out"] or (said_stop and check_phone):
            return None

        # Do we already have this failure, or a newer one for the same parcel?
        known = db.execute(
            """SELECT 1 FROM conversations
               WHERE shipment_id = %s AND (ndr_id = %s OR attempted_at > %s)""",
            (shipment["id"], delivery["ndr_id"], delivery["attempted_at"]),
        ).fetchone()
        if known:
            return None

        end_old_chat(db, shipment["id"])

        new_chat = db.execute(
            """INSERT INTO conversations (shipment_id, ndr_id, reason_code,
                                          courier_remark, attempt_no, attempted_at)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            (
                shipment["id"], delivery["ndr_id"], delivery["reason_code"],
                delivery["courier_remark"], delivery["attempt_no"], delivery["attempted_at"],
            ),
        ).fetchone()
        add_event(db, new_chat["id"], f"Delivery failed: {delivery['reason_code'].replace('_', ' ').lower()}")
        return new_chat["id"]


def end_old_chat(db, shipment_id):
    """The parcel failed again, so its open chat (if any) is out of date."""
    old = db.execute(
        """UPDATE conversations
           SET state = 'Closed', outcome = 'failed_again', resolved_at = now()
           WHERE shipment_id = %s AND resolved_at IS NULL RETURNING id""",
        (shipment_id,),
    ).fetchone()
    if old is None:
        return

    # Cancel its stuck changes, or we could send yesterday's booking today
    db.execute(
        """UPDATE tms_writes SET status = 'failed', last_error = 'delivery failed again'
           WHERE conversation_id = %s AND status = 'pending'""",
        (old["id"],),
    )
    add_event(db, old["id"], "Delivery failed again, a new chat was started")


def sync_page(account_id, tms_key, page):
    """Copy one page. Return the page to read next, and how many chats are new."""
    new_chats = 0
    reply = tms_client.get_failed_page(tms_key, page)

    # One transaction for the whole page: saving once is much faster than 50 times
    with connect() as db, db.transaction():
        for delivery in reply["data"]:
            try:
                if save_delivery(db, account_id, delivery):
                    new_chats += 1
            except Exception as error:
                # One bad delivery must not block the others.
                # Print only the type: the message could contain a phone number.
                print(f"Could not save a delivery: {type(error).__name__}")

    # After the last page, start again from page 1
    return reply["next_page"] or 1, new_chats


def finish_pending():
    """Send stuck changes again, with the same key as the first time."""
    with connect() as db:
        # Younger than 2 minutes? A live chat may still be sending it.
        stuck = db.execute(
            """SELECT tms_writes.*, shipments.awb, shipments.account_id
               FROM tms_writes
               JOIN conversations ON conversations.id = tms_writes.conversation_id
               JOIN shipments ON shipments.id = conversations.shipment_id
               WHERE status = 'pending'
                 AND tms_writes.created_at < now() - interval '2 minutes'
               ORDER BY tries, tms_writes.id LIMIT %s""",
            (STUCK_EACH_MINUTE,),
        ).fetchall()

    for write in stuck:
        error_name = "not saved in the TMS"
        try:
            with connect() as db:
                tms_key = get_tms_key(db, write["account_id"])
            send = tms_client.ACTIONS[write["action"]]
            saved = send(tms_key, write["awb"], **write["data"], key=write["key"])
        except Exception as error:
            saved = False
            error_name = type(error).__name__

        with connect() as db:
            if saved:
                mark_done(db, write)
            else:
                mark_failed_try(db, write, error_name)
        if saved:
            tell_customer(write)


def tell_customer(write):
    """The customer is still waiting to hear that their change was saved."""
    chat_id = write["conversation_id"]
    with chat.chat_locks[str(chat_id)]:
        if chat.load_chat(chat_id)["state"] == "Saving":
            replies = chat.finish_change(chat_id, write["action"])
            chat.send_replies(chat_id, replies)


def mark_done(db, write):
    db.execute(
        """UPDATE tms_writes SET status = 'done', tries = tries + 1, verified_at = now()
           WHERE id = %s""",
        (write["id"],),
    )
    add_event(db, write["conversation_id"], f"Saved and checked in the TMS: {write['action']}")


def mark_failed_try(db, write, error_name):
    db.execute(
        "UPDATE tms_writes SET tries = tries + 1, last_error = %s WHERE id = %s",
        (error_name, write["id"]),
    )

    # Keep trying a STOP for as long as it takes. Other changes go to a person.
    if write["tries"] + 1 < MAX_TRIES or write["action"] == "opt-out":
        return

    db.execute("UPDATE tms_writes SET status = 'failed' WHERE id = %s", (write["id"],))
    db.execute(
        """UPDATE conversations SET state = 'NeedsOps', escalation_reason = 'tms_not_verified',
                                    needs_ops_at = now()
           WHERE id = %s AND resolved_at IS NULL""",
        (write["conversation_id"],),
    )
    add_event(db, write["conversation_id"], f"Sent to the ops team, TMS change failed: {write['action']}")


def find_chats(condition, *values, limit=50):
    """Find open chats that wait for the customer, and that no person has taken over."""
    with connect() as db:
        rows = db.execute(
            f"""SELECT conversations.id FROM conversations
                JOIN shipments ON shipments.id = shipment_id
                WHERE state IN ('Collecting', 'Confirming') AND NOT human_takeover
                  AND NOT shipments.opted_out AND {condition}
                  AND NOT EXISTS (SELECT 1 FROM opt_outs WHERE opt_outs.phone = shipments.phone
                                  AND opt_outs.account_id = shipments.account_id)
                ORDER BY conversations.created_at DESC LIMIT %s""",
            (*values, limit),
        ).fetchall()
    return [row["id"] for row in rows]


def start_new_chats():
    for chat_id in find_chats("first_contacted_at IS NULL", limit=NEW_CHATS_EACH_MINUTE):
        try:
            chat.start_chat(chat_id)
        except Exception as error:
            # One bad parcel must not block the others. We try it again next minute.
            print(f"Could not start a chat: {type(error).__name__}")


def follow_up():
    """One reminder, and later a person. Silence never returns a parcel."""
    minutes = "%s * interval '1 minute'"

    for chat_id in find_chats(
        f"reminder_sent_at IS NULL AND last_message_at < now() - {minutes}", REMINDER_AFTER
    ):
        send_reminder(chat_id)

    # The customer wrote nothing after the reminder
    for chat_id in find_chats(
        f"reminder_sent_at < now() - {minutes} AND last_message_at < now() - {minutes}",
        ESCALATE_AFTER - REMINDER_AFTER, ESCALATE_AFTER - REMINDER_AFTER,
    ):
        with chat.chat_locks[str(chat_id)]:
            silent_chat = chat.load_chat(chat_id)
            chat.send_to_ops(silent_chat, "no_reply")
            chat.save_chat(silent_chat)


def send_reminder(chat_id):
    with chat.chat_locks[str(chat_id)]:
        waiting_chat = chat.load_chat(chat_id)
        with connect() as db:
            db.execute("UPDATE conversations SET reminder_sent_at = now() WHERE id = %s", (chat_id,))
        _, question = chat.rules_for_chat.ask_again(waiting_chat)
        chat.save_chat(waiting_chat)
        chat.send_replies(chat_id, ["reminder", *question])


def run():
    """Repeat forever. A problem in one round never stops the next one."""
    tms_key = os.environ["TMS_KEY"]
    with connect() as db:
        account_id = save_account(db, tms_key)

    page = 1  # our bookmark

    while True:
        for job in (finish_pending, follow_up, start_new_chats):
            try:
                job()
            except Exception as error:
                print(f"Problem in {job.__name__}: {type(error).__name__}")

        first_page = page
        total_new = 0
        try:
            for _ in range(PAGES_EACH_MINUTE):
                last_page = page
                page, new_chats = sync_page(account_id, tms_key, page)
                total_new += new_chats
                if page == 1:
                    break  # we have read them all
            print(f"Read pages {first_page} to {last_page}: {total_new} new chats")
        except Exception as error:
            print(f"Could not read page {page}: {type(error).__name__}")

        time.sleep(60)


if __name__ == "__main__":
    run()
