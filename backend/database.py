# Connects to Postgres, creates the tables, and keeps TMS keys safe.

import hashlib
import os
from pathlib import Path

from cryptography.fernet import Fernet
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

load_dotenv()

SCHEMA_FILE = Path(__file__).parent / "schema.sql"


# Opening a connection is slow, so we keep up to 10 open and share them
pool = ConnectionPool(
    lambda: os.environ["DATABASE_URL"],
    min_size=1,
    max_size=10,
    open=False,
    kwargs={"row_factory": dict_row},  # each row comes back as a dictionary
    check=ConnectionPool.check_connection,  # replace a connection that has died
)


def connect():
    """Borrow a connection. It saves by itself, and goes back at the end:

    with connect() as db:
        db.execute(...)
    """
    pool.open()  # does nothing if it's already open
    return pool.connection()


def create_tables():
    """Create any tables that are missing."""
    with connect() as db:
        db.execute(SCHEMA_FILE.read_text())


def save_account(db, tms_key):
    """Save a TMS key, encrypted, and return its account id."""
    # The same key always gives the same fingerprint,
    # but nobody can turn the fingerprint back into the key
    key_hash = hashlib.sha256(tms_key.encode()).hexdigest()
    locker = Fernet(os.environ["SECRET_KEY"])
    encrypted_key = locker.encrypt(tms_key.encode()).decode()

    # If we already know this key, keep the account we have
    db.execute(
        """INSERT INTO tms_accounts (key_hash, encrypted_key) VALUES (%s, %s)
           ON CONFLICT (key_hash) DO NOTHING""",
        (key_hash, encrypted_key),
    )
    row = db.execute(
        "SELECT id FROM tms_accounts WHERE key_hash = %s", (key_hash,)
    ).fetchone()
    return row["id"]


def get_tms_key(db, account_id):
    """Return the real TMS key of an account."""
    row = db.execute(
        "SELECT encrypted_key FROM tms_accounts WHERE id = %s", (account_id,)
    ).fetchone()
    locker = Fernet(os.environ["SECRET_KEY"])
    return locker.decrypt(row["encrypted_key"]).decode()
