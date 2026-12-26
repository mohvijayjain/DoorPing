# DoorPing: database tables

Six tables in PostgreSQL. The code is in [`backend/schema.sql`](../backend/schema.sql).

## How they connect

```mermaid
erDiagram
    tms_accounts ||--o{ shipments : "owns"
    tms_accounts ||--o{ opt_outs : "keeps"
    shipments ||--o{ conversations : "has"
    conversations ||--o{ timeline : "records"
    conversations ||--o{ tms_writes : "makes"

    tms_accounts {
        int id PK
        text key_hash UK
        text encrypted_key
    }
    shipments {
        int id PK
        int account_id FK
        text awb
        text brand
        text payment_mode
        int cod_amount
        text customer_name
        text phone
        text language
        jsonb address
        boolean opted_out
    }
    conversations {
        uuid id PK
        int shipment_id FK
        text ndr_id
        text reason_code
        text courier_remark
        int attempt_no
        timestamptz attempted_at
        text state
        text language
        jsonb details
        boolean human_takeover
        text escalation_reason
        text outcome
        numeric cost_inr
        timestamptz created_at
        timestamptz first_contacted_at
        timestamptz last_message_at
        timestamptz reminder_sent_at
        timestamptz needs_ops_at
        timestamptz resolved_at
    }
    timeline {
        int id PK
        uuid conversation_id FK
        text kind
        text text
        timestamptz created_at
    }
    tms_writes {
        int id PK
        uuid conversation_id FK
        text action
        jsonb data
        text key UK
        text status
        int tries
        text last_error
        timestamptz created_at
        timestamptz verified_at
    }
    opt_outs {
        int account_id PK, FK
        text phone PK
        timestamptz created_at
    }
```

- **PK** (primary key): the unique ID of a row.
- **FK** (foreign key): points to a row in another table.
- **UK** (unique key): no two rows can have the same value.

The same picture in plain text:

```text
tms_accounts
   |
   |  account_id
   |
   +--> opt_outs     1 account -> many blocked phones
   |
   +--> shipments    1 account -> many parcels
           |
           |  shipment_id
           v
        conversations     1 parcel -> many conversations, only 1 open at a time
           |
           |  conversation_id
           |
           +--> timeline     1 conversation -> many events
           |
           +--> tms_writes   1 conversation -> many TMS changes
```

## Each connection

| From | To | Joined by | Meaning |
|---|---|---|---|
| `shipments` | `tms_accounts` | `account_id` | Says which TMS key to use, and keeps each account's data apart |
| `opt_outs` | `tms_accounts` | `account_id` | A STOP in one account doesn't affect another |
| `conversations` | `shipments` | `shipment_id` | A parcel can fail twice, so it can have more than one conversation |
| `timeline` | `conversations` | `conversation_id` | Every message and event belongs to one conversation |
| `tms_writes` | `conversations` | `conversation_id` | Every TMS change belongs to one conversation |

`opt_outs` and `shipments` also share a phone number. That isn't a foreign key. Our code looks it up.

## What the less obvious columns hold

| Column | Values |
|---|---|
| `tms_accounts.encrypted_key` | The TMS key, encrypted. The secret that unlocks it is in the server's settings, not in the database |
| `tms_accounts.key_hash` | A fingerprint of the key, so we can find its account without decrypting anything |
| `shipments.language` | The language the TMS says the customer prefers |
| `conversations.language` | The language they really write in |
| `conversations.state` | `Collecting`, `Confirming`, `Saving`, `Resolved`, `NeedsOps`, `Closed`, `OptedOut` |
| `conversations.details` | What the customer has told us so far, such as the date and slot |
| `conversations.human_takeover` | True when a person has taken over, so the bot stays quiet |
| `conversations.escalation_reason` | Why it needs a person: `wants_human`, `already_received`, `no_reply`, `tms_not_verified`, `tms_rejected`, `unclear`, `error` |
| `conversations.outcome` | How it ended: `rescued`, `returned`, `opted_out`, `closed`, `failed_again` |
| `conversations.cost_inr` | Total LLM and message cost so far |
| `timeline.kind` | `customer`, `bot`, `agent` (what the bot understood), `ops`, `tms` |
| `tms_writes.action` | `reattempt`, `address`, `payment-mode`, `rto`, `opt-out` |
| `tms_writes.status` | `pending`, `done`, `failed` |
| `tms_writes.verified_at` | When we read the shipment back and saw the change |

## Rules the database enforces

1. **Accounts stay apart.** The same `awb` can exist in two accounts without mixing.
2. **One failure, one chat.** The webhook and polling can't both start a chat for the same failure.
3. **One open chat per parcel.** A second one can't start until the first has ended.
4. **No key is used for two writes.**

```sql
UNIQUE (account_id, awb)            -- on shipments
UNIQUE (shipment_id, ndr_id)        -- on conversations
UNIQUE (key)                        -- on tms_writes

CREATE UNIQUE INDEX one_open_chat
    ON conversations (shipment_id)
    WHERE resolved_at IS NULL;
```

`resolved_at` is filled whenever a chat ends, whatever the outcome. A chat waiting for the ops team is still open.

## Rules our code follows

1. **Save before sending.** The `tms_writes` row is saved as `pending` before we call the TMS. After a crash, we find the pending rows and retry with the same key.
2. **Delivery fails again while a chat is open:** end the old chat as `failed_again`, then start a new one.
3. **STOP comes first.** We save it in `shipments.opted_out` and `opt_outs` before telling the TMS.
4. **Before we contact anyone first** (a new chat or a reminder), we check their phone in `opt_outs`.
5. **When a test starts a chat,** we check only `shipments.opted_out`. The sandbox gives different test parcels the same phone number, so checking the phone would let one STOP test block the tests after it.

## Example: one parcel through every table

The customer picks Saturday evening and says yes. All values are made up, and only the main columns are shown.

| Table | Row |
|---|---|
| `tms_accounts` | id 1 |
| `shipments` | id 10, account_id **1**, awb AWB1 |
| `conversations` | id C1, shipment_id **10**, ndr_id NDR1, state Resolved, outcome rescued |
| `tms_writes` | id 1, conversation_id **C1**, action reattempt, key K1, status done |
| `opt_outs` | No row, because this customer never said STOP |

`timeline` has one row for each step, all with conversation_id **C1**:

| kind | text |
|---|---|
| bot | We missed you today. Which day works? |
| customer | Saturday evening |
| bot | Saturday evening, is that right? |
| customer | Yes |
| tms | Booking saved and checked |
| bot | Done, it's booked for Saturday evening |
