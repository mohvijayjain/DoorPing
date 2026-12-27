# Discovery note: Dellivery NDR rescue

**In one line:** when a cash-on-delivery parcel fails, DoorPing chats with the customer in their language, fixes the problem, and saves the fix in Dellivery's transport system (TMS).

Sources: the client brief, the kick-off call, 2,000 failed deliveries, 300 sample chats, and our own tests on the sandbox.

## 1. The users

| Who | What they need |
|---|---|
| **Customer** | To fix the delivery in one short chat, without calling anyone |
| **NDR desk** (Fatima's team, 40 people) | To see every chat, and step in when a person is needed |
| **Operations head** (Ritu) | To know how many parcels were rescued, and the cost of each |
| **Courier** | The right day, slot and address in the app, and never the same parcel twice |
| **Brand** | Fewer returns, and no promises made in its name |

## 2. Today's process

1. The courier can't deliver, and marks the parcel as failed (an NDR).
2. The desk copies failures into a spreadsheet and calls customers one by one.
3. They reach about 35%, usually after the parcel is already marked for return.
4. Each return costs the brand ₹150 to ₹200.

**The real problem is time.** Most failures can be fixed, but the call comes too late.

## 3. What the data shows

| Reason for failure | Share of 2,000 | What fixes it |
|---|---|---|
| Customer not reachable | 38% | A new day and slot |
| Address issue | 23% | House number, landmark, correct pincode |
| Customer asked for a later day | 14% | A new day and slot |
| Customer refused | 13% | A new day, or a return |
| Cash not ready | 12% | Pay online, or a new day |

- **About 87% are not refusals**, so there is something to fix.
- **51% are already on the second attempt**, so there may not be many chances left.
- **31% have no preferred language.** We start in English and switch when the customer replies. Hinglish is never listed in the TMS, but it is 88 of the 300 sample chats.

## 4. How we measure success

| Measure | Today | Target | Who set it |
|---|---|---|---|
| RTO rate on pilot brands | 31% | Below 24% in 4 weeks | Client |
| Re-attempt success | Not given | Above 70% | Client |
| Median time to resolve | Not given | Under 2 hours | Client |
| First message after a failure | Often too late | Within 30 minutes | Client |
| Cost per rescued parcel | Not given | Under ₹10 | Client |
| Double bookings | Happened last quarter | 0 | Client |
| Messages after STOP | Not given | 0 | Client (legal) |

**"Rescued" means the fix is saved and checked in the TMS.** It does not mean the parcel was delivered. RTO rate and re-attempt success can only be measured in a real pilot.

## 5. Scope

| In this pilot | Not in this pilot |
|---|---|
| Web chat in English, Hinglish, Hindi and Tamil | Real WhatsApp messages |
| New slot, new address, pay online, return, STOP | Refunds, discounts or any promise |
| Saving each change once, and reading it back | Changing courier routes |
| Console with live list, takeover and reports | Separate logins for each desk member |
| One reminder, then the desk | Voice calls |
| Polling the TMS for failures | The webhook, because it drops events |

## 6. Main decisions

1. **The AI understands, the code decides.** The AI only turns a message into fields such as "reschedule, tomorrow, evening". Code checks the rules and calls the TMS.
2. **Replies are fixed templates.** The bot can't invent a discount.
3. **Nothing is saved until the customer says yes.**
4. **We say "booked" only after reading the parcel back.** In the sandbox, a `200` reply did not always mean the change was saved.

## 7. Risks

| Risk | What we do |
|---|---|
| **Double booking** when the TMS saves but its reply is lost | Save the plan first, retry with the same key, then read it back |
| **Personal details reach the AI** | Hide phone numbers, names, emails and pincodes. Addresses are read by code. An unusual address could still slip through, so this needs a legal review |
| **Messaging someone who said STOP** | Block them in our database first. The TMS list doesn't show old opt-outs, so we also read the parcel before the first message |
| **TMS limit of 30 calls a minute** | We start 8 new chats a minute, about 480 an hour. A backlog of 2,000 takes about 4 hours, so meeting 30 minutes at full volume **needs a higher limit** |
| **TMS or AI is down** | Changes wait in our database and are retried. If all AI models fail, simple rules read the message, and the desk gets the rest |
| **Wrong Hindi or Tamil wording** | Templates still need a check by native speakers |

## 8. Questions for the client

1. What hours do morning, afternoon and evening cover?
2. At what hours may we message customers? The bot has no quiet hours yet.
3. Can the TMS limit be raised for the pilot?
4. How many attempts are allowed before a parcel is returned?
5. Which brands join first?
