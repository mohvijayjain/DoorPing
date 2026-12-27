# DoorPing

DoorPing saves failed deliveries. When a courier can't deliver a parcel, it chats with the customer in their language, fixes the problem, and saves the fix in Dellivery's transport system (TMS).

**Live link:** https://doorping-f0cjbghagjhwanh2.indiasouthcentral-01.azurewebsites.net

Built for India AI Open, Round 2 (Forward Deployed Engineer).

## The main idea

**The AI understands the customer. Code makes every decision.**

```mermaid
flowchart LR
    TMS["Dellivery TMS"] --> W["Worker"]
    W --> DB[("Postgres")]
    DB <--> C["Chat engine"]
    P["Customer chat page"] <--> C
    C <-->|"personal details hidden"| AI["AI model"]
    C -->|"save, then read back"| TMS
    DB <--> O["Ops console"]
```

1. The worker copies failed deliveries from the TMS.
2. The bot sends the first message, based on why the delivery failed.
3. The AI turns the customer's reply into simple fields. Code checks the rules.
4. The customer says yes, and code saves the change in the TMS.
5. Code reads the parcel back. Only then does the bot say it is done.

## What it does

- Chats in English, Hinglish, Hindi and Tamil
- Books a new slot, corrects an address, switches to online payment, or starts a return
- Checks that a pincode is served before saving an address
- Never books twice, even if the TMS loses its reply
- Hides personal details before any text goes to the AI
- Stops for good when a customer says STOP
- Sends one reminder, then passes the chat to the ops team
- Gives the ops team a live list, takeover, a timeline for each parcel, and reports

## The code

| File | What it does |
|---|---|
| `backend/api.py` | The web server and the test hooks |
| `backend/chat.py` | Runs a conversation |
| `backend/understand.py` | Asks the AI what a message means |
| `backend/decide.py`, `rules.py` | Decide the next step and check dates and slots |
| `backend/replies.py` | Every message the bot can send |
| `backend/safety.py` | STOP, and hiding personal details |
| `backend/tms_client.py`, `rate_limit.py` | The only code that calls the TMS |
| `backend/worker.py` | New failures, reminders and stuck changes |
| `backend/ops.py`, `report.py`, `customer.py` | Data for the console, reports and chat page |
| `frontend/src` | The console and the chat page (React) |

More detail: [discovery note](docs/discovery.md), [how it works](docs/workflow.md), [database tables](docs/schema.md).

## Run it

You need Python 3.12, [uv](https://docs.astral.sh/uv/), Node and PostgreSQL.

```bash
cd frontend
npm install
npm run build

cd ../backend
cp .env.example .env      # then fill in your own values
uv run uvicorn api:app
```

Open http://127.0.0.1:8000. Run the tests from `backend` with `uv run pytest`.

Run only one server process. The TMS call limit is counted in memory, so two processes would go over it.

## Test hooks

Switched on with `EVAL_HOOKS=true`.

| Call | Send | Get back |
|---|---|---|
| `POST /api/eval/conversations` | `{"awb", "tms_api_key"}` | `{"conversation_id", "messages"}` |
| `POST /api/eval/conversations/{id}/messages` | `{"text"}` | `{"messages"}` |

## Known limits

- It is a web chat, not real WhatsApp.
- The TMS allows 30 calls a minute for each key. Many chats at once on one key have to wait.
- Hindi and Tamil wording has not been checked by native speakers.
- "Rescued" means the fix was saved, not that the parcel was delivered.
