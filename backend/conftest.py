# Shared setup for all tests. Pytest loads this file by itself.
#
# The database tests use a real, small Postgres. Starting it takes about
# 15 seconds. Its files are kept in .test_db, not in git.

from pathlib import Path

import pixeltable_pgserver
import pytest
import requests
from cryptography.fernet import Fernet

import database
import fake_tms
import rate_limit
import tms_client
import worker


class FakeClock:
    """A pretend clock, so waiting takes no real time."""

    def __init__(self):
        self.now = 0
        self.waits = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.waits.append(seconds)
        self.now += seconds


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """Before every test: use the fake TMS and the fake clock."""
    fake_tms.reset()
    rate_limit.call_times.clear()
    clock = FakeClock()
    monkeypatch.setattr(tms_client, "TMS_URL", "http://fake")
    monkeypatch.setattr(requests, "request", fake_tms.fake_request)
    monkeypatch.setattr(tms_client, "time", clock)
    monkeypatch.setattr(worker, "time", clock)
    monkeypatch.setattr(rate_limit, "time", clock)
    return clock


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
        db.autocommit = True  # save each change at once, so the worker can see it
        yield db
