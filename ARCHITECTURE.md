# Architecture

**One rule explains the design: the AI understands the customer, and code makes every decision.**

## 1. Diagram

```mermaid
flowchart TD
    TMS["Dellivery TMS"]
    subgraph APP["One Python process on Azure"]
        W["Worker thread<br/>new failures, reminders, retries"]
        E["Chat engine (LangGraph)<br/>understand, decide, save"]
        S["Safety<br/>STOP, hide personal details"]
        C["TMS client<br/>limit, retry, read back"]
        A["FastAPI<br/>chat, console, test hooks"]
    end
    DB[("PostgreSQL")]
    AI["AI model on Groq"]
    P["Customer chat page"] <--> A
    O["Ops console"] <--> A
    T["Test hooks"] <--> A
    A <--> E
    W --> E
    E --> S
    S -->|"hidden details only"| AI
    E --> C
    W --> C
    C <--> TMS
    E <--> DB
    W <--> DB
    A <--> DB
```

| Part | File | Its job |
|---|---|---|
| Web server | `api.py`, `customer.py`, `ops.py` | Serves the pages, the console and the test hooks |
| Chat engine | `chat.py` | Runs one customer message through all the steps |
| Understanding | `understand.py` | Turns a message into fields. Simple messages don't need the AI |
| Decisions | `decide.py`, `rules.py` | Choose the next step, and check dates, slots and addresses |
| Safety | `safety.py` | Finds STOP, and hides personal details |
| TMS client | `tms_client.py`, `rate_limit.py` | The only code that calls the TMS |
| Worker | `worker.py` | Copies new failures, sends reminders, finishes stuck changes |

## 2. One message

1. Save the customer's message.
2. Is it STOP? Block the customer in our database first, then tell the TMS.
3. Has a person taken over? Then the bot stays silent.
4. Hide phone numbers, emails, pincodes and the customer's name. Our own code reads addresses.
5. The AI, or our word lists, return an intent, a day and a slot.
6. Code checks the rules and asks for what is missing.
7. The customer says yes. Only then does code save the change in the TMS.
8. Code reads the parcel back. Only then does the bot say it is done.

## 3. Data model

```mermaid
erDiagram
    tms_accounts ||--o{ shipments : "owns"
    tms_accounts ||--o{ opt_outs : "keeps"
    shipments ||--o{ conversations : "has"
    conversations ||--o{ timeline : "records"
    conversations ||--o{ tms_writes : "makes"
```

| Table | One row is |
|---|---|
| `tms_accounts` | One TMS key, stored encrypted |
| `shipments` | One parcel |
| `conversations` | One failed delivery and its chat |
| `timeline` | One message or event |
| `tms_writes` | One change for the TMS, with its idempotency key |
| `opt_outs` | One phone number that said STOP |

The database itself makes sure that one failure gets one chat, one parcel has only one open chat, and no key is used for two changes. All columns are in [docs/schema.md](docs/schema.md).

## 4. Never booking twice

The dangerous case: the TMS saves a booking, but its reply gets lost.

1. Save the change as `pending`, with a new key, **before** calling the TMS.
2. Retry with the **same key**, so the TMS doesn't save it again.
3. Read the parcel back. That is the only proof we trust.
4. If the server crashes, the worker finds the `pending` row and continues with the same key.

## 5. Trade-offs

| We chose | Instead of | Why | What it costs us |
|---|---|---|---|
| AI only fills in fields | An AI agent that calls the TMS | It can't invent a booking or a discount | New kinds of requests need new code |
| Fixed reply templates | Replies written by the AI | Safe promises, and the same answer every time | Less natural, and four languages to maintain |
| Polling | The webhook | The client said the webhook drops events | New failures arrive about a minute later, or more with a backlog |
| Worker inside the web server | A separate worker | Both share one count of TMS calls | We can run only one server process |
| Call count in memory | Redis | Nothing extra to run | The count restarts when the server restarts |
| Waiting jobs in PostgreSQL | A message queue | They survive a crash, in a database we already have | Checked once a minute, not at once |
| Pages ask again every few seconds | WebSockets | Simple, and it recovers by itself | A few seconds late, and more requests |
| One shared console password | A login for each person | Enough for a pilot. It is switched off while judging | We can't tell which person took over a chat |
| Azure App Service, always on | Serverless, such as Vercel | The worker must run all the time | We pay for a server even when it is quiet |

## 6. What to change for full scale

- **Ask for a higher TMS limit.** At 30 calls a minute we start about 480 chats an hour.
- **Move the call count to Redis**, so more than one server can run.
- **Give each person their own login**, and keep a record of who did what.
- **Add quiet hours and real WhatsApp.**

More detail: [how it works](docs/workflow.md) and the [discovery note](docs/discovery.md).
