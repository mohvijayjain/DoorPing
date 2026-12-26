# The web server. Run it with:  uv run uvicorn api:app

import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import chat
import customer
import ops
import tms_client
import worker
from database import connect, create_tables, save_account


@asynccontextmanager
async def lifespan(app):
    """When the server starts: create the tables, and start the worker beside it."""
    create_tables()
    if os.getenv("RUN_WORKER") == "true":
        # Same program, so the worker and the chats share one TMS call limit
        threading.Thread(target=worker.run, daemon=True).start()
    yield


app = FastAPI(title="DoorPing", lifespan=lifespan)
app.include_router(customer.router)
app.include_router(ops.router)


@app.get("/health")
def health():
    with connect() as db:
        db.execute("SELECT 1")
    return {"status": "ok"}


# ---------- Test hooks, only switched on with EVAL_HOOKS=true ----------

class NewChat(BaseModel):
    awb: str
    tms_api_key: str


class Message(BaseModel):
    text: str


def check_hooks_are_on():
    if os.getenv("EVAL_HOOKS") != "true":
        raise HTTPException(404)


def as_messages(texts):
    return [{"text": text} for text in texts]


@app.post("/api/eval/conversations")
def start_test_chat(new_chat: NewChat):
    check_hooks_are_on()
    try:
        found = tms_client.get_failed_delivery(new_chat.tms_api_key, new_chat.awb)
    except Exception as error:
        print(f"Test chat could not read the TMS: {type(error).__name__}")
        raise HTTPException(502, "Could not read this delivery from the TMS")
    if found is None:
        raise HTTPException(404, "No open failed delivery for this awb")

    with connect() as db:
        account_id = save_account(db, new_chat.tms_api_key)
        worker.save_delivery(db, account_id, found, check_phone=False)
        row = db.execute(
            """SELECT conversations.id FROM conversations JOIN shipments ON shipments.id = shipment_id
               WHERE account_id = %s AND ndr_id = %s""",
            (account_id, found["ndr_id"]),
        ).fetchone()
    if row is None:
        raise HTTPException(409, "This customer has opted out")

    try:
        messages = chat.start_chat(row["id"]) or last_bot_message(row["id"])
    except Exception as error:
        print(f"Test chat could not start: {type(error).__name__}")
        raise HTTPException(502, "Could not read this parcel from the TMS")
    if not messages:
        raise HTTPException(409, "This customer has opted out")
    return {"conversation_id": str(row["id"]), "messages": as_messages(messages)}


def last_bot_message(chat_id):
    """The chat was already started, so show where it stands."""
    with connect() as db:
        rows = db.execute(
            """SELECT text FROM timeline WHERE conversation_id = %s AND kind = 'bot'
               ORDER BY id DESC LIMIT 1""",
            (chat_id,),
        ).fetchall()
    return [row["text"] for row in rows]


@app.post("/api/eval/conversations/{chat_id}/messages")
def send_test_message(chat_id: UUID, message: Message):
    check_hooks_are_on()
    replies = chat.handle_message(chat_id, message.text)
    if replies is None:
        raise HTTPException(404, "No such conversation")
    return {"messages": as_messages(replies)}


# ---------- The website. Build it first with:  npm run build ----------

WEBSITE = Path(__file__).parent.parent / "frontend" / "dist"

if WEBSITE.exists():
    app.mount("/assets", StaticFiles(directory=WEBSITE / "assets"))

    @app.get("/{page:path}")
    def website(page):
        """React decides which page to show, so every address gets the same file."""
        if page.startswith("api/"):
            raise HTTPException(404)
        return FileResponse(WEBSITE / "index.html")
