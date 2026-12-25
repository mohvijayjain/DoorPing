# The sync worker. Every minute it:
#   1. finishes TMS changes that got stuck
#   2. copies new failed deliveries from the TMS into our database
#
# Run it with:  uv run worker.py

import os
import time

from psycopg.types.json import Jsonb

import tms_client
from database import connect, get_tms_key, save_account

# 10 pages and 3 stuck changes use about 19 of our 28 calls a minute.
# The rest are left for live chats.
PAGES_EACH_MINUTE = 10
STUCK_EACH_MINUTE = 3
MAX_TRIES = 3

# Which function sends each kind of change
ACTIONS = {
    "reattempt": tms_client.book_delivery,
    "address": tms_client.update_address,
    "payment-mode": tms_client.switch_to_prepaid,
    "rto": tms_client.return_to_seller,
    "opt-out": tms_client.opt_out,
}


def add_event(db, conversation_id, text):
    db.execute(
        "INSERT INTO timeline (conversation_id, kind, text) VALUES (%s, 'tms', %s)",
        (conversation_id, text),
    )


def save_delivery(db, account_id, delivery):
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
        if said_stop or shipment["opted_out"]:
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

        chat = db.execute(
            """INSERT INTO conversations (shipment_id, ndr_id, reason_code,
                                          courier_remark, attempt_no, attempted_at)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            (
                shipment["id"], delivery["ndr_id"], delivery["reason_code"],
                delivery["courier_remark"], delivery["attempt_no"], delivery["attempted_at"],
            ),
        ).fetchone()
        add_event(db, chat["id"], f"Delivery failed: {delivery['reason_code']}")
        return chat["id"]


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
            send = ACTIONS[write["action"]]
            saved = send(tms_key, write["awb"], **write["data"], key=write["key"])
        except Exception as error:
            saved = False
            error_name = type(error).__name__

        with connect() as db:
            if saved:
                mark_done(db, write)
            else:
                mark_failed_try(db, write, error_name)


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
        """UPDATE conversations SET state = 'NeedsOps', escalation_reason = 'tms_not_verified'
           WHERE id = %s AND resolved_at IS NULL""",
        (write["conversation_id"],),
    )
    add_event(db, write["conversation_id"], f"Sent to the ops team, TMS change failed: {write['action']}")


def run():
    """Repeat forever. A problem in one round never stops the next one."""
    tms_key = os.environ["TMS_KEY"]
    with connect() as db:
        account_id = save_account(db, tms_key)

    page = 1  # our bookmark

    while True:
        try:
            finish_pending()
        except Exception as error:
            print(f"Could not finish stuck changes: {type(error).__name__}")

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
