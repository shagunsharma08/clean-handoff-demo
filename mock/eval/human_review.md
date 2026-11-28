# Human review of the AI judge (spot-check of every score)

I read all 12 handoff notes and every judge score in `eval_report.md`. The AI judge made
three kinds of mistakes, all in the plain summary's favour or against it, corrected below.

| Measure | Plain AI summary | Clean Handoff | Change from judge |
|---|---|---|---|
| Right charge | 6/6 | 6/6 | S4 plain: judge said wrong, but the note names StreamFlix $64.18 on Nov 20. Corrected to right. |
| Customer facts | 19/20 | 20/20 | No change |
| Promises captured | 4/8 | 8/8 | No change |
| Questions still to ask flagged | 0/4 | 4/4 | No change |
| Risks flagged clearly | 0/2 | 2/2 | S6 plain hints "not yet opened despite previous bot message" but doesn't say what was promised. Counted as not clearly flagged. |
| Invented items | 0 | 0 | Judge flagged 6 in plain; all 6 were bank-record or case-system details (transaction IDs, "no dispute opened"), which the plain summary was given. False positives, removed. |
| Claims labeled unverified | dropped | dropped | Judge was inconsistent ("Customer states..." counted sometimes, not others). Not reported. |

Judge models were mixed (gemini-3.5-flash-lite for most notes, gemini-3.8-flash for 3) because
the main model was overloaded. Since every score above was checked by hand, the mix doesn't change the result.

**What it shows:** given the same chat, transactions and case status, a plain AI summary got the
charge and the customer's story right. What it lost was the state of the case: half the promises,
every question still to ask, and both risks the agent needed to act on.

**Limits:** 6 scripted scenarios with fictional data; one run; the checklist reflects what this
design set out to carry, so Clean Handoff was built to meet it. This tests the design, not real-world accuracy.
