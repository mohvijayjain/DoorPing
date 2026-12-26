# DoorPing: how the system works

DoorPing contacts a customer after a failed delivery, fixes the problem over chat, and saves the result in Dellivery's transport system (TMS).

**One rule explains the design: the LLM understands the customer, and code makes every decision.**

> Status: this is the plan. Nothing here is built yet.

**Words used here**

| Word | Meaning |
|---|---|
| NDR | Non-delivery report: a delivery that failed |
| AWB | The shipment's tracking number |
| RTO | Return to origin: the parcel goes back to the seller |
| TMS | Transport management system: Dellivery's shipment software |
| COD | Cash on delivery |

---

## 1. The big picture

```mermaid
flowchart TD
    TMS["Dellivery TMS"] -->|"failed deliveries"| SYNC["Sync worker"]
    SYNC --> DB[("Postgres")]
    DB --> ENGINE["Conversation engine"]
    CHAT["Customer chat page"] <--> ENGINE
    EVAL["Test hooks"] <--> ENGINE
    ENGINE <-->|"masked text only"| LLM["LLM"]
    ENGINE --> CLIENT["TMS client"]
    CLIENT -->|"save and check"| TMS
    DB <--> OPS["Ops console"]
```

| Part | Its job |
|---|---|
| **Sync worker** | Brings new failed deliveries in from the TMS |
| **Conversation engine** | Decides what to ask, what to save and when to stop |
| **LLM** | Turns a customer's message into simple fields |
| **TMS client** | The only code allowed to call the TMS |
| **Customer chat page** | WhatsApp-style chat |
| **Ops console** | Where the ops team watches, takes over and sees results |
| **Postgres** | Stores shipments, chats, TMS writes and the timeline |

The chat page and the test hooks use the same engine, so what the tests check is what customers get.

---

## 2. One delivery, start to finish

1. The courier can't reach Rahul. The TMS records a failed delivery.
2. The sync worker picks it up.
3. The engine sees "customer not reachable" and asks: *"Are you available tomorrow, Friday 25 December?"*
4. Rahul replies: *"kal nahi, Saturday shaam ko"*.
5. Code hides any personal details. The LLM returns: reschedule, Saturday, evening, Hinglish.
6. Code checks the date: within 3 days, not a Sunday.
7. The bot asks: *"Saturday 26 December, shaam ko. Sahi hai?"*
8. Rahul replies: *"Haan sahi hai"*.
9. The TMS client books it, then reads the shipment back to check.
10. The bot says it is booked. The ops console shows the shipment as rescued.

---

## 3. Bringing in failed deliveries

- **Poll the TMS feed** on a schedule, one page at a time, until `next_page` is empty.
- **Also accept the webhook** for speed. It sometimes drops events, so polling is what we rely on.
- **Save each NDR once.** If the same `ndr_id` arrives twice, the second is ignored.
- **One active conversation per shipment.**

Loading 2,000 events at 50 per page takes 40 calls, and we stop at 28 calls a minute. So the worker uses at most 18 of them: 4 pages, 8 first messages and 2 stuck changes. The other 10 are always left for live chats.

---

## 4. The first message

| Reason code | What the bot opens with | What it needs to collect |
|---|---|---|
| `CUSTOMER_NOT_REACHABLE` | "Are you available tomorrow?" | Day and slot |
| `FUTURE_DELIVERY_REQUESTED` | "Which day suits you?" | Day and slot |
| `ADDRESS_ISSUE` | "Please send your full address" | House and street, landmark, pincode |
| `COD_NOT_READY` | "Would you like to pay online instead?" | Yes to prepaid, or a new day |
| `CUSTOMER_REFUSED` | "Was there a problem with the order?" | Return it, or a new day |

If the courier's remark says "not ordered", the bot first asks whether someone at home placed the order. If the customer insists, it does not argue.

**Language:** use `preferred_language` if the TMS has it, otherwise English. When the customer replies, switch to their language and script. English, Hinglish, Hindi and Tamil are supported.

Quick-reply buttons only send text, so typing always works too.

---

## 5. What happens to every customer message

```mermaid
flowchart TD
    A["Message arrives"] --> B["Save to timeline"]
    B --> C{"Is it STOP?"}
    C -->|"yes"| D["Opt out and end"]
    C -->|"no"| E{"Has a human taken over?"}
    E -->|"yes"| F["Bot stays silent"]
    E -->|"no"| G["Hide personal details"]
    G --> H{"Is it an address?"}
    H -->|"yes"| I["Code reads the address"]
    H -->|"no"| J["LLM reads the message"]
    I --> K["Code checks the rules"]
    J --> K
    K --> L{"Is everything collected?"}
    L -->|"no"| M["Ask for what is missing"]
    L -->|"yes"| N["Ask the customer to confirm"]
    N --> O{"Did they say yes?"}
    O -->|"yes"| P["Save to TMS and check it"]
    O -->|"no"| M
    P --> Q["Tell the customer the result"]
```

### What the LLM returns

```json
{
  "intent": "reschedule",
  "day": "saturday",
  "slot": "evening",
  "language": "hinglish",
  "confidence": "high"
}
```

Allowed intents: `reschedule`, `confirm_yes`, `confirm_no`, `prepaid`, `refuse`, `not_ordered`, `opt_out`, `abuse`, `asks_discount`, `off_topic`, `already_received`, `wants_human`, `unclear`.

Anything else is rejected and treated as `unclear`. The LLM never calls the TMS and never calculates a date.

### Replies

Replies are fixed templates in each language, filled in by code. They cannot invent a discount or a booking.

---

## 6. Conversation states

```mermaid
stateDiagram-v2
    [*] --> Collecting
    Collecting --> Confirming: details complete
    Confirming --> Collecting: customer corrects something
    Confirming --> Saving: customer says yes
    Saving --> Resolved: TMS checked
    Saving --> NeedsOps: could not verify
    Collecting --> NeedsOps: no reply after one reminder
    Confirming --> NeedsOps: no reply after one reminder
    Collecting --> Closed: abuse
    Collecting --> OptedOut: STOP
    Confirming --> OptedOut: STOP
    Resolved --> Confirming: customer wants a change
    Resolved --> [*]
    Closed --> [*]
    OptedOut --> [*]
```

STOP works in every state. A person can also take over in any state except `OptedOut`.

### When the customer doesn't reply

The clock starts at the bot's last unanswered message. Any reply resets it.

| No reply for | What happens |
|---|---|
| 1 hour | One reminder |
| 2 hours | Goes to the ops team, who can call or take over the chat |
| 4 hours (2 with the ops team) | Marked critical in the ops console |

- **One reminder only.** This is the client's rule, so it is fixed in code and not a setting.
- **Silence never returns an order.** Only a clear request does, after the customer confirms it.
- The customer can still reply later, and the chat continues. If a person has taken over, the bot stays silent.
- The times are our starting values, not the client's. We should adjust them after seeing how fast customers really reply.

```env
REMINDER_AFTER_MINUTES=60
ESCALATE_AFTER_MINUTES=120
CRITICAL_AFTER_MINUTES=120  # counted from when the ops team got the chat
```

### When the problem is solved

The chat is resolved as soon as the change is verified in the TMS. The last message asks if the issue is resolved. "Need more help" opens the chat again and keeps the booking:

> Your delivery is booked for Saturday evening. Is your issue resolved?

We don't wait for an answer. If the customer writes again, the chat opens again.

---

## 7. Rules checked by code

| Rule | If it fails |
|---|---|
| Day is today to 3 days ahead, Indian time | Offer the nearest valid day |
| Day is not a Sunday | Offer a valid day before or after it |
| Slot is morning, afternoon or evening | Ask which slot |
| Pincode has 6 digits | Ask for it again |
| Pincode is serviceable, checked with the TMS | Explain, and ask for another |
| Address has house/street, landmark and pincode | Ask only for the missing part |
| Customer has said yes to the exact details | Do not save anything |

---

## 8. Saving to the TMS safely

| Outcome | TMS call |
|---|---|
| New day and slot | `POST /v1/shipments/{awb}/reattempt` |
| New address | `POST /v1/shipments/{awb}/address` |
| Pay online | `POST /v1/shipments/{awb}/payment-mode` |
| Return to seller | `POST /v1/shipments/{awb}/rto` |
| STOP | `POST /v1/shipments/{awb}/opt-out` |

**The dangerous case:** the TMS saves the booking, but its reply gets lost. Trying again carelessly would book it twice.

```mermaid
sequenceDiagram
    participant E as Engine
    participant D as Postgres
    participant T as TMS
    E->>D: Save the planned write with key K1
    E->>T: Book Saturday evening, key K1
    T--xE: Booking saved, reply lost
    E->>T: Same request, same key K1
    T-->>E: Already done, no second booking
    E->>T: Read the shipment
    T-->>E: Saturday evening
    E->>D: Mark as verified
```

1. Save the write and its `Idempotency-Key` in our database **before** calling the TMS.
2. Every retry uses the **same key**.
3. On a 5xx error or timeout, wait a little longer each time, then retry.
4. On a 429, wait for the time given in `Retry-After`.
5. On any other 4xx, don't retry. The request itself is wrong.
6. Read the shipment back and compare it.
7. **Say "booked" only after step 6.** If it can't be verified, tell the customer the team will confirm, and send it to ops.

Every TMS API key gets its own limit of 30 requests a minute.

### What we found in the sandbox (24 December 2026)

| Test | Result |
|---|---|
| Same booking, **same** key | Booked once |
| Same booking, **new** key | Recorded **twice** in the timeline |
| Different booking, **new** key | Replaces the old one. The TMS keeps one `next_attempt`, but its timeline shows both |
| Different booking, **old** key | Returns `200` but changes nothing |
| Sunday | Rejected with `422 SUNDAY` |

So:

- **New details always get a new key.** Reusing an old key looks like success but saves nothing.
- **A `200` is not proof.** Only reading the shipment back tells us what is really booked.
- **Never send a booking that is already there.** We compare with the current `next_attempt` first.

---

## 9. Difficult customers

| Customer | What the bot does | TMS update |
|---|---|---|
| Says STOP | Confirms once, then never messages again | Opt-out |
| Is abusive | One calm reply with an ops contact, then closes | None |
| Goes off-topic | Brings them back to the delivery | None |
| Asks for a discount or refund | Says it can't offer that; offers a new day or a return | None |
| Changes their mind before confirming | Updates the details and confirms again | After they say yes |
| Changes their mind after booking | Confirms the new details, then updates the booking | New booking with a new key, after they say yes |
| Says it already arrived | Sends to ops | None |
| Tries to trick the bot | Treated as off-topic; the LLM has no power to act | None |
| Doesn't reply | One reminder after 1 hour, then sends to ops after 2 | None |

**STOP is not the same as the word "stop".** "Stop wasting my time" is abuse, not an opt-out. Code matches a message that is only "STOP". Clear requests like "don't message me again" are caught by the LLM as `opt_out`.

The chat page also has a **Stop messages** button. It asks "Stop all messages about your deliveries?" and then sends the word STOP, so the button and the typed word use the same code. Opting out does not return the parcel.

**The TMS list hides old opt-outs.** `GET /v1/ndr` still shows parcels of people who already said STOP, without saying so. So before the first message we read the parcel itself, and never write to someone with `opted_out: true`.

On opt-out, we block the customer in our own database first, then tell the TMS. Even if the TMS is down, nobody messages them.

---

## 10. Protecting personal details

Legal's rule: no customer phone numbers or addresses in third-party AI logs.

- Names, phone numbers, emails, pincodes and addresses are removed **before** any text goes to the LLM.
- **Addresses are read by our own code**, never by the LLM.
- If code thinks a message might contain an address but can't read it, the bot asks for the parts one by one. The message is not sent to the LLM.
- Our logs hide the same details. TMS keys are never logged.
- The ops console shows full details, because the team needs them, so it requires a login.

---

## 11. When things break

| Problem | What happens |
|---|---|
| Main LLM is down or at its limit | Use the backup LLM |
| Both LLMs are down | Simple word rules handle yes, no, days and slots; anything else goes to ops |
| TMS is down | The write stays saved and is retried; the customer isn't told it's booked |
| Our server restarts | State is in Postgres, so conversations and reminders continue |
| Two messages arrive together | They're handled one at a time per conversation |

---

## 12. Ops workspace

| Page | Purpose | Priority |
|---|---|---|
| **Overview** | The main numbers, live | P0 |
| **Conversations** | Live list with filters, chat view, human takeover | P0 |
| **Shipment details** | Full history and what the agent decided (the Rescue Receipt) | P0 |
| **Rescue Radar** | Shipments that need a person, most urgent first | P1 |
| **Evaluation Lab** | Results on the 300 sample chats | P1 |
| **Brand settings** | Tone, languages and allowed actions | P1 |
| **Analytics** | Failure patterns by brand, city and language | P2 |

**Take over** stops the bot and lets a person type. **Return to bot** hands it back. The list updates live using Server-Sent Events.

### Rescue Radar

A shipment appears here when the bot can't finish the job alone. Its score is a simple sum, and the page shows the reasons, so the team can see why it's at the top.

| Reason | Points |
|---|---|
| Customer asked for a person | 4 |
| TMS update could not be verified | 4 |
| More than 2 hours since the failed delivery | 3 |
| Second or later delivery attempt | 2 |
| No reply after the reminder | 2 |

These points are our starting guess. The ops team should adjust them after seeing real cases. Customers who opted out never appear here.

### Rescue Receipt

Every shipment has a record of what happened and when:

```text
10:01  Delivery failure received
10:02  Customer contacted
10:04  Hinglish detected
10:04  Customer asked for Saturday evening
10:04  Rules checked: valid
10:05  Customer confirmed
10:05  TMS reply lost
10:05  Retried with the same key
10:06  Booking verified in the TMS
```

### Numbers we show

| Number | How it's calculated |
|---|---|
| Contacted | Customers sent a first message |
| Resolved | Conversations that ended with a clear outcome |
| Rescued % | Shipments with a verified re-attempt, new address or prepaid switch ÷ contacted. Shown overall, by brand and by language |
| Time to resolve | Median and average time from first message to outcome |
| Cost per rescue | (LLM cost + message cost) ÷ rescued shipments. Target: under ₹10 |
| Human help rate | Conversations a person took over ÷ contacted |
| Possible freight saved | Rescued shipments × ₹150 to ₹200 |
| Money still at risk | Unresolved shipments × ₹150 to ₹200 |

"Rescued" means the problem was fixed, not that the parcel was delivered. So freight saved is always labelled **possible**. Real savings need delivery results from a live rollout.

---

## 13. Settings for each brand

Each brand has one config file: tone, allowed actions and languages. The engine reads it before replying. Safety rules can't be switched off by a brand.

---

## 14. Automated test hooks

Turned on with an environment setting.

| Hook | What it does |
|---|---|
| `POST /api/eval/conversations` | Takes `awb` and `tms_api_key`, reads the NDR from the TMS, returns the first message |
| `POST /api/eval/conversations/{id}/messages` | Takes one customer message, and replies only after any TMS update has finished |

---

## 15. How we test it

| Test | What it proves |
|---|---|
| Fake TMS that loses replies, returns 500s and sends 429s | Exactly one booking every time |
| The 300 sample chats, without any used as prompt examples | Correct outcome, by reason and language |
| Our own harder chats | Typos, mixed languages, Sundays, changed minds, two requests at once |
| Search all LLM prompts and logs for personal details | Nothing leaks |
| Full run against the live link | It works where it will be judged |

---

## 16. Priorities and build order

**P0: must ship**
- All six mandatory requirements (M1 to M6), including the pincode check
- The exact test hooks
- A working live deployment
- Replies in Hindi and Tamil script

**P1: makes us stand out**
- Testing on the 300 sample chats, and cost per rescue
- Brand settings
- Rescue Radar

**P2: only if P0 and P1 work on the live link**
- Failure simulator
- Analytics page
- Voice call for customers who don't reply

| Date | Work | Finished when |
|---|---|---|
| **24 Dec** | Discovery note, TMS client and tests, database, sync worker | One booking survives a lost reply |
| **25 Dec** | Conversation engine, safety rules, test hooks, **first deployment** | The live link completes a chat in all four languages |
| **26 Dec** | Run the sample chats and fix failures; chat page and P0 ops pages; then P1 | All P0 items work on the live link |
| **27 Dec** | Final fixes, README, walkthrough practice, **submit by 6 PM** | Submitted, with time to spare |

No new features on 27 December.

### Failure simulator (P2)

A demo page where a reviewer triggers TMS errors, rate limits, lost replies, duplicate events or LLM failures, and watches DoorPing recover. It runs against our own fake TMS, the same one our tests use. It never touches live conversations or the test hooks.

### Tools

| Layer | Tool |
|---|---|
| Frontend | React, TypeScript, Tailwind, shadcn/ui |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| LLM | `gpt-oss-120b` on Groq, plus a backup |
| Background work | A worker that reads its jobs from Postgres |
| Live updates | Server-Sent Events |
| Tests | Pytest, plus a few Playwright checks on the main screens |
| Hosting | Azure App Service (Basic B1, Always On) and Azure Database for PostgreSQL |

Free plans that sleep are not used, because the live link is tested automatically.

---

## 17. Open questions

1. **What times do the slots cover?** The docs don't say. We need this so we don't offer "this morning" in the evening.
2. ~~How long before the reminder?~~ Decided: 1 hour, then ops after 2. See section 6.
3. **After an address or prepaid update, should the bot also book a day?** Suggested: save the update, then offer a day, and book it only if the customer confirms.
4. **Which backup LLM?** To be chosen after checking limits and Tamil quality.
