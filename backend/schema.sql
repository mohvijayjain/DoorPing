-- The 6 tables. docs/schema.md explains how they connect.
-- Safe to run again: it only creates what is missing.

CREATE TABLE IF NOT EXISTS tms_accounts (
    id            INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    key_hash      TEXT NOT NULL UNIQUE,   -- a fingerprint, to find the account
    encrypted_key TEXT NOT NULL           -- the real TMS key, encrypted
);

CREATE TABLE IF NOT EXISTS shipments (
    id            INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id    INT NOT NULL REFERENCES tms_accounts (id),
    awb           TEXT NOT NULL,          -- the tracking number
    brand         TEXT,
    payment_mode  TEXT,
    cod_amount    INT,
    customer_name TEXT,
    phone         TEXT,
    language      TEXT,                   -- what the TMS says they prefer
    address       JSONB,
    opted_out     BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (account_id, awb)
);

CREATE TABLE IF NOT EXISTS conversations (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shipment_id        INT NOT NULL REFERENCES shipments (id),

    -- The failed delivery
    ndr_id             TEXT NOT NULL,
    reason_code        TEXT NOT NULL,
    courier_remark     TEXT,
    attempt_no         INT,
    attempted_at       TIMESTAMPTZ,

    -- Where the chat is now
    state              TEXT NOT NULL DEFAULT 'Collecting',
    language           TEXT,              -- what the customer really writes in
    details            JSONB NOT NULL DEFAULT '{}',
    human_takeover     BOOLEAN NOT NULL DEFAULT FALSE,
    escalation_reason  TEXT,
    outcome            TEXT,
    cost_inr           NUMERIC NOT NULL DEFAULT 0,

    -- When things happened
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    first_contacted_at TIMESTAMPTZ,
    last_message_at    TIMESTAMPTZ,
    reminder_sent_at   TIMESTAMPTZ,
    resolved_at        TIMESTAMPTZ,       -- empty while the chat is open

    UNIQUE (shipment_id, ndr_id)          -- one failure, one chat
);

-- Added later, so older databases get it too: when the ops team had to step in
ALTER TABLE conversations ADD COLUMN IF NOT EXISTS needs_ops_at TIMESTAMPTZ;

-- Only one open chat for each parcel
CREATE UNIQUE INDEX IF NOT EXISTS one_open_chat
    ON conversations (shipment_id)
    WHERE resolved_at IS NULL;

CREATE TABLE IF NOT EXISTS timeline (
    id              INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES conversations (id),
    kind            TEXT NOT NULL,        -- customer, bot, agent, ops or tms
    text            TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Makes it fast to find the messages of one chat
CREATE INDEX IF NOT EXISTS timeline_of_chat ON timeline (conversation_id);

CREATE TABLE IF NOT EXISTS tms_writes (
    id              INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES conversations (id),
    action          TEXT NOT NULL,
    data            JSONB NOT NULL,
    key             TEXT NOT NULL UNIQUE, -- the Idempotency-Key
    status          TEXT NOT NULL DEFAULT 'pending',
    tries           INT NOT NULL DEFAULT 0,
    last_error      TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    verified_at     TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS opt_outs (
    account_id INT NOT NULL REFERENCES tms_accounts (id),
    phone      TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (account_id, phone)
);
