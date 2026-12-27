# DoorPing

DoorPing saves failed deliveries. When a courier can't deliver a parcel, it chats with the customer in their language, fixes the problem, and saves the fix in Dellivery's transport system (TMS).

**Live link:** https://doorping-f0cjbghagjhwanh2.indiasouthcentral-01.azurewebsites.net

Built for India AI Open, Round 2 (Forward Deployed Engineer).

## Test login

| Page | How to open it |
|---|---|
| [Ops console](https://doorping-f0cjbghagjhwanh2.indiasouthcentral-01.azurewebsites.net) | No login while judging |
| [Sample customer chat](https://doorping-f0cjbghagjhwanh2.indiasouthcentral-01.azurewebsites.net/chat/37912606-1e76-4728-83fb-04921ca345a2) | No login |
| Test hooks | No login. Send your own `tms_api_key` |

The console normally needs a password (`OPS_PASSWORD`). It is open only for judging, with `OPS_OPEN=true`, because all customer data comes from the Dellivery sandbox.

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

## Feature status

| Requirement | Status |
|---|---|
| **M1** Discovery note | ✅ Done: [docs/discovery.md](docs/discovery.md) |
| **M2** TMS client: retries, call limit, pages, no double booking | ✅ Done |
| **M3** Chat agent in English, Hinglish, Hindi and Tamil | ✅ Done |
| **M4** Saving to the TMS, and a timeline for each parcel | ✅ Done |
| **M5** Ops console: live list, filters, takeover, reports | ✅ Done |
| **M6** Safety: hidden personal details, no promises, STOP | ✅ Done |
| **G1** Cost per rescue | ✅ In Reports. Counts AI cost only |
| **G1** Test run on the 300 sample chats | ✅ 300 of 300 with `backend/run_samples.py`: fake TMS, word rules only, no LLM. The client's file is not in this repo |
| **G2** Settings for each brand | ❌ Not built |
| **Bonus** Pincode check | ✅ Done |
| **Bonus** Replies in Hindi and Tamil script | ✅ Done. Not yet checked by native speakers |
| **Bonus** Voice call | ❌ Not built |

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

More detail: [architecture](ARCHITECTURE.md), [discovery note](docs/discovery.md), [how it works](docs/workflow.md), [database tables](docs/schema.md).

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

## AI usage log

The product itself uses `gpt-oss-120b` on Groq, only to understand customer messages.

I built it with **Claude Code**:

| Work | What the AI did | What I did |
|---|---|---|
| Planning | Compared options and explained them | Chose the stack and the design, and asked for the simplest code |
| Backend | Wrote most of the code and tests | Set the rules, asked for changes, tested the chats |
| Frontend | Made prototypes and wrote the React code | Chose the design and asked for several redesigns |
| Testing | Ran chats on the sandbox and the live link | Checked the results |
| Deployment | Set up Azure in the browser and uploaded the code | Approved each step and entered the secrets |
| Documents | Wrote the drafts | Reviewed and corrected them |

One example of a problem found this way: the TMS list doesn't show who opted out earlier, so the bot messaged a sandbox customer who had already said STOP. Now we read the parcel before the first message.

## Known limits

- It is a web chat, not real WhatsApp.
- The TMS allows 30 calls a minute for each key. Many chats at once on one key have to wait.
- Hindi and Tamil wording has not been checked by native speakers.
- "Rescued" means the fix was saved, not that the parcel was delivered.
