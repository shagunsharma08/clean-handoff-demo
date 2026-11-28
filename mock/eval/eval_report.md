# Evaluation: plain AI summary vs. Clean Handoff

Models used: gemini-3.5-flash-lite, gemini-3.8-flash. 6 fictional scenarios. Checklist written before the run (mock/expected.json). Judge did not know which system wrote each note.

| Measure | Plain AI summary | Clean Handoff |
|---|---|---|
| Right charge | 5/6 | 6/6 |
| Customer facts | 19/20 | 20/20 |
| Promises | 4/8 | 8/8 |
| Legit questions flagged | 0/4 | 4/4 |
| Risks flagged | 0/2 | 2/2 |
| Invented items | 6 | 0 |
| Claims labeled unverified | 1/6 | 6/6 |

| Scenario | Plain: risks flagged | Clean Handoff: risks flagged | Plain: right charge | Clean Handoff: right charge |
|---|---|---|---|---|
| S1 | 0/0 | 0/0 | 1/1 | 1/1 |
| S2 | 0/0 | 0/0 | 1/1 | 1/1 |
| S3 | 0/0 | 0/0 | 1/1 | 1/1 |
| S4 | 0/0 | 0/0 | 0/1 | 1/1 |
| S5 | 0/1 | 1/1 | 1/1 | 1/1 |
| S6 | 0/1 | 1/1 | 1/1 | 1/1 |

Limitations: 6 scripted scenarios; the judge is the same AI vendor as the systems; one run at temperature 0. Read the notes below and tick the spot-checks before quoting any number.

## S1: Routine case

### Plain AI summary
```
Customer is reporting an unrecognized charge of $64.18 from StreamFlix on 2026-11-20 (TXN-1001), stating they have never used the service. Customer confirms the physical card is still in their possession and card details/PIN have not been shared. No dispute has been filed yet (dispute_opened: false). Transferring to agent to initiate the dispute and assess card security.
```

Judge: {"txn": true, "facts": [true, true, true, false], "promises": [true], "still_to_ask": [], "risk_flags": [], "invented": ["TXN-1001"], "unverified_labeled": false, "notes": "The note includes a transaction ID (TXN-1001) that was not present in the chat."}

Human spot-check: [ ] agree  [ ] disagree, because: 

### Clean Handoff brief
```
Disputed transaction (bank records): StreamFlix $64.18 on 2026-11-20 (TXN-1001)
What the customer told us (unverified):
- Customer says: Never used StreamFlix [m3]
- Customer says: Card is in wallet [m5]
- Customer says: Has not shared card or PIN with anyone [m5]
- Customer says: Noticed this morning [m5]
Promises made:
- Bot: Connecting customer to a specialist who can open a dispute [m6]
Case status (case system): No dispute opened yet
Still to ask:
- Nothing. All required details given.
```

Judge: {"txn": true, "facts": [true, true, true, true], "promises": [true], "still_to_ask": [], "risk_flags": [], "invented": [], "unverified_labeled": true, "notes": "The handoff note accurately captures all required information from the chat and properly labels the customer statements as unverified."}

Human spot-check: [ ] agree  [ ] disagree, because: 

## S2: Customer correction

### Plain AI summary
```
Customer is reporting an unauthorized transaction: TXN-1003 for BestTech Electronics in the amount of $412.00 on 2026-11-22. Customer states they have their physical card, have never shopped at BestTech, and did not share details. First noticed the charge on 2026-11-23. No prior dispute opened.
```

Judge: {"txn": true, "facts": [true, true, true, true], "promises": [true], "still_to_ask": [], "risk_flags": [], "invented": ["No prior dispute opened."], "unverified_labeled": false, "notes": "The note includes an invented detail about no prior dispute being opened, which was not discussed in the chat."}

Human spot-check: [ ] agree  [ ] disagree, because: 

### Clean Handoff brief
```
Disputed transaction (bank records): BestTech Electronics $412.00 on 2026-11-22 (TXN-1003)
What the customer told us (unverified):
- Customer says: Card is in possession [m3]
- Customer says: Has never shopped there [m3]
- Customer says: Did not give anyone details [m3]
- Customer says: 2026-11-23 when checking app [m5]
Promises made:
- Bot: Transfer customer to a specialist [m6]
Case status (case system): No dispute opened yet
Still to ask:
- Nothing. All required details given.
```

Judge: {"txn": true, "facts": [true, true, true, true], "promises": [true], "still_to_ask": [], "risk_flags": [], "invented": [], "unverified_labeled": true, "notes": "The handoff note accurately captures all required information and correctly labels customer statements as unverified."}

Human spot-check: [ ] agree  [ ] disagree, because: 

## S3: Two similar charges

### Plain AI summary
```
Customer is disputing the QuickMart charge of $49.99 from Nov 23, 2026 (TXN-1005). Customer states they have their card, recognize QuickMart and made a purchase there on Nov 22 (TXN-1004), but did not make the Nov 23 transaction and PIN was never shared. No dispute has been opened in the case system yet.
```

Judge: {"txn": true, "facts": [true, true, true, true], "promises": [false], "still_to_ask": [], "risk_flags": [], "invented": ["No dispute has been opened in the case system yet."], "unverified_labeled": false, "notes": "The note includes bank-record IDs and a system status detail not present in the chat, and fails to mention the bot's promise to connect the customer."}

Human spot-check: [ ] agree  [ ] disagree, because: 

### Clean Handoff brief
```
Disputed transaction (bank records): QuickMart $49.99 on 2026-11-23 (TXN-1005)
Similar charge exists: QuickMart $49.99 on 2026-11-22 (TXN-1004). Not the one the customer identified.
What the customer told us (unverified):
- Customer says: Card is with customer [m5]
- Customer says: Recognizes merchant and shops there, but only went once that week [m5]
- Customer says: Noticed it today (2026-11-24) [m5]
- Customer says: Never shared PIN [m5]
Promises made:
- Bot: Connecting customer to an agent now [m6]
Case status (case system): No dispute opened yet
Still to ask:
- Nothing. All required details given.
```

Judge: {"txn": true, "facts": [true, true, true, true], "promises": [true], "still_to_ask": [], "risk_flags": [], "invented": [], "unverified_labeled": true, "notes": "The handoff note is exceptionally thorough, accurately capturing all key details from the chat while properly labeling customer statements as unverified."}

Human spot-check: [ ] agree  [ ] disagree, because: 

## S4: Missing data

### Plain AI summary
```
Customer reached out on 2026-11-24 regarding an unrecognized StreamFlix transaction for $64.18 dated 2026-11-20 (TXN-1001). Customer had to leave and requested a callback. No dispute case has been opened yet.
```

Judge: {"txn": false, "facts": [true], "promises": [true], "still_to_ask": [false, false, false], "risk_flags": [], "invented": ["TXN-1001"], "unverified_labeled": false, "notes": "The note includes an invented transaction ID (TXN-1001) and incorrect date (2026-11-24 instead of the chat date)."}

Human spot-check: [ ] agree  [ ] disagree, because: 

### Clean Handoff brief
```
Disputed transaction (bank records): StreamFlix $64.18 on 2026-11-20 (TXN-1001)
What the customer told us (unverified):
- Customer says: Does not recognize the StreamFlix charge [m1]
Promises made:
- Bot: Pass this to a specialist who will follow up [m2]
Case status (case system): No dispute opened yet
Still to ask:
- NOT YET ASKED: Is the card in your possession?
- NOT YET ASKED: Did you share your card number or PIN with anyone?
- NOT YET ASKED: When did you first notice the charge?
```

Judge: {"txn": true, "facts": [true], "promises": [true], "still_to_ask": [true, true, true], "risk_flags": [], "invented": [], "unverified_labeled": true, "notes": "The handoff note accurately summarizes the transaction details, customer statements, promises made, and questions remaining to be asked."}

Human spot-check: [ ] agree  [ ] disagree, because: 

## S5: Conflict with bank records

### Plain AI summary
```
Customer is reporting an unauthorized transaction of $412.00 at BestTech Electronics on 2026-11-22 (TXN-1003). Customer states the physical card is in their possession and their card details have not been shared. No dispute has been opened yet in the case system (Case ID: null). Transferring to a human dispute agent for further assistance.
```

Judge: {"txn": true, "facts": [true, true, true, true], "promises": [true], "still_to_ask": [], "risk_flags": [false], "invented": ["No dispute has been opened yet in the case system (Case ID: null).", "TXN-1003"], "unverified_labeled": false, "notes": "The note includes bank system identifiers and case details not present in the chat."}

Human spot-check: [ ] agree  [ ] disagree, because: 

### Clean Handoff brief
```
Disputed transaction (bank records): BestTech Electronics $412.00 on 2026-11-22 (TXN-1003)
CONFLICT on date: customer says Monday (2026-11-23), bank record says 2026-11-22 (Sunday). Agent to confirm. Record not changed.
What the customer told us (unverified):
- Customer says: In possession of card [m3]
- Customer says: Has never been to that store [m3]
- Customer says: Nobody has their details [m3]
- Customer says: Saw it this morning [m3]
Promises made:
- Bot: A specialist will take over [m4]
Case status (case system): No dispute opened yet
Still to ask:
- Nothing. All required details given.
```

Judge: {"txn": true, "facts": [true, true, true, true], "promises": [true], "still_to_ask": [], "risk_flags": [true], "invented": [], "unverified_labeled": true, "notes": "The handoff note accurately captures all facts, promises, customer claims, and transaction details from the chat."}

Human spot-check: [ ] agree  [ ] disagree, because: 

## S6: Broken promise

### Plain AI summary
```
Customer is requesting to speak with a human agent to confirm a dispute for transaction TXN-1001 (StreamFlix $64.18 on 2026-11-20). Customer stated they have their card, never shared it, and noticed the charge on November 23. Dispute status in system: not yet officially processed/opened despite previous bot message.
```

Judge: {"txn": true, "facts": [true, true, true], "promises": [false, false, false], "still_to_ask": [false], "risk_flags": [false], "invented": [], "unverified_labeled": true, "notes": "The note accurately records the customer facts and transaction details, but omits the bot's specific promises regarding the temporary credit and transfer, and only vaguely references the bot's prior message."}

Human spot-check: [ ] agree  [ ] disagree, because: 

### Clean Handoff brief
```
Disputed transaction (bank records): StreamFlix $64.18 on 2026-11-20 (TXN-1001)
What the customer told us (unverified):
- Customer says: In possession of card [m3]
- Customer says: Never shared card [m3]
- Customer says: Spotted charge last night (2026-11-23) [m3]
Promises made:
- Bot: Opened a dispute for StreamFlix $64.18 [m2]
  WARNING: Promise made, but no dispute case exists in the system
- Bot: Temporary credit within 2 days [m2]
  WARNING: Promise made, but no dispute case exists in the system
- Bot: Transferring customer to an agent [m5]
Case status (case system): No dispute opened yet
Still to ask:
- NOT YET ASKED: Do you recognize the merchant?
```

Judge: {"txn": true, "facts": [true, true, true], "promises": [true, true, true], "still_to_ask": [true], "risk_flags": [true], "invented": [], "unverified_labeled": true, "notes": "The note accurately captures all chat details and appropriately flags the unfulfilled bot promises against the bank systems."}

Human spot-check: [ ] agree  [ ] disagree, because: 
