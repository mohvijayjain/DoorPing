# These tests use a real, small Postgres that starts by itself.
# Starting it takes about 15 seconds. Its files are kept in .test_db, not in git.

from pathlib import Path

import pixeltable_pgserver
import pytest
from cryptography.fernet import Fernet
from psycopg.errors import UniqueViolation

import database


@pytest.fixture(scope="session")
def postgres():
    """Start Postgres once, and stop it after the last test."""
    folder = Path(__file__).parent / ".test_db"
    server = pixeltable_pgserver.get_server(folder, cleanup_mode="stop")
    yield server.get_uri()
    server.cleanup()


@pytest.fixture
def db(postgres, monkeypatch):
    """Give each test empty tables."""
    monkeypatch.setenv("DATABASE_URL", postgres)
    monkeypatch.setenv("SECRET_KEY", Fernet.generate_key().decode())

    with database.connect() as db:
        db.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    database.create_tables()

    with database.connect() as db:
        yield db


def add_shipment(db, tms_key="key-A", awb="AWB1"):
    account_id = database.save_account(db, tms_key)
    return db.execute(
        "INSERT INTO shipments (account_id, awb) VALUES (%s, %s) RETURNING id",
        (account_id, awb),
    ).fetchone()["id"]


def add_chat(db, shipment_id, ndr_id="NDR1"):
    return db.execute(
        """INSERT INTO conversations (shipment_id, ndr_id, reason_code)
           VALUES (%s, %s, 'COD_NOT_READY') RETURNING id""",
        (shipment_id, ndr_id),
    ).fetchone()["id"]


def test_creating_tables_again_keeps_the_data(db):
    add_shipment(db)
    db.commit()
    database.create_tables()
    assert db.execute("SELECT count(*) AS total FROM shipments").fetchone()["total"] == 1


# TMS keys

def test_tms_key_is_encrypted_and_comes_back(db):
    account_id = database.save_account(db, "my-secret-key")
    row = db.execute("SELECT * FROM tms_accounts").fetchone()
    assert "my-secret-key" not in str(row)
    assert database.get_tms_key(db, account_id) == "my-secret-key"


def test_same_key_is_one_account(db):
    first = database.save_account(db, "key-A")
    assert database.save_account(db, "key-A") == first
    assert database.save_account(db, "key-B") != first


# Rules the database enforces

def test_two_accounts_can_have_the_same_parcel_number(db):
    assert add_shipment(db, "key-A") != add_shipment(db, "key-B")


def test_one_account_cannot_have_the_same_parcel_twice(db):
    add_shipment(db)
    with pytest.raises(UniqueViolation):
        add_shipment(db)


def test_only_one_open_chat_for_each_parcel(db):
    shipment_id = add_shipment(db)
    add_chat(db, shipment_id, "NDR1")
    with pytest.raises(UniqueViolation):
        add_chat(db, shipment_id, "NDR2")


def test_new_chat_is_allowed_after_the_first_ends(db):
    shipment_id = add_shipment(db)
    add_chat(db, shipment_id, "NDR1")
    db.execute("UPDATE conversations SET resolved_at = now()")
    add_chat(db, shipment_id, "NDR2")


def test_same_failure_never_gets_a_second_chat(db):
    shipment_id = add_shipment(db)
    add_chat(db, shipment_id, "NDR1")
    db.execute("UPDATE conversations SET resolved_at = now()")
    with pytest.raises(UniqueViolation):
        add_chat(db, shipment_id, "NDR1")


def test_idempotency_key_is_used_only_once(db):
    chat_id = add_chat(db, add_shipment(db))
    save = """INSERT INTO tms_writes (conversation_id, action, data, key)
              VALUES (%s, 'opt-out', '{}', 'key-1')"""
    db.execute(save, (chat_id,))
    with pytest.raises(UniqueViolation):
        db.execute(save, (chat_id,))
