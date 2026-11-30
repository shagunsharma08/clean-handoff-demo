# Clean Handoff

A customer-reviewed, source-linked brief for the moment a debit-card dispute moves from AI chat to a human agent.

**[Live prototype](https://clean-handoff.streamlit.app/)** · **[Case study](https://shagunsharma08.github.io/clean_handoff_casestudy.html)**

Independent project. Inspired by public Deloitte and CFPB research; not affiliated with either. All customers, transactions and chats are fictional, and no real actions are taken.

## The problem

When a customer reports an unrecognized charge in chat and is transferred to a person, they often start over. In CFPB complaint narratives I reviewed, the customer's story was usually clear. What got lost was the state of the case: what the bank had already promised or decided.

## What it does

1. **Customer preview.** Before transfer, the customer checks what will be shared and corrects their own statements. Bank records are read-only.
2. **Agent brief.** The disputed charge from bank records, the customer's statements labeled unverified with a link to the exact chat message, the bot's promises checked against the case system, conflicts, and only the questions not yet asked.

## Design: AI extracts, code decides

- Gemini extracts statements and promises from the chat. Any item that doesn't point to a real message from the right speaker is dropped.
- Code, not the AI, matches the disputed charge to bank records. Similar charges are never guessed between.
- Customer corrections never overwrite the original; both are shown.
- If the bot says "dispute opened" and the case system has no case, the agent is warned.

## Results

Six scripted scenarios, each with expected outcomes written before building. All six pass.

Against a plain AI summary given the same chat, transactions and case status (AI-judged, every score checked by hand):

| Measure | Plain AI summary | Clean Handoff |
|---|---|---|
| Right charge | 6/6 | 6/6 |
| Customer facts | 19/20 | 20/20 |
| Bot promises captured | 4/8 | 8/8 |
| Questions still to ask | 0/4 | 4/4 |
| Risks flagged clearly | 0/2 | 2/2 |
| Invented items | 0 | 0 |

The plain summary kept the customer's story but lost the state of the case. Limits: six fictional scenarios, one run; the checklist reflects what this design set out to carry. See [`mock/eval/human_review.md`](mock/eval/human_review.md).

## Repository map

| File | What it is |
|---|---|
| `app.py` | Streamlit app: customer preview and agent brief |
| `brief.py` | Rule logic: transaction matching, conflicts, promise checks, missing questions |
| `extract.py` | Gemini extraction with source validation, retries and model fallback |
| `baseline.py` | Plain-summary comparison and scoring |
| `mock/scenarios.json` | Six fictional test scenarios |
| `mock/ai_cache/` | Saved Gemini extractions, so the demo runs without an API key |
| `mock/expected.json` | Evaluation checklist, written before the comparison ran |
| `mock/eval/` | Comparison outputs, scores and hand review |
| `filter_complaints.py` | Filter for the CFPB complaint narratives archive |

## Run it locally

```
pip install -r requirements.txt
streamlit run app.py
```

To re-run the AI extraction or the comparison, set a free `GEMINI_API_KEY` and run `python extract.py --redo` or `python baseline.py --redo`.

---
Shagun Sharma · [LinkedIn](https://www.linkedin.com/in/shagun/) · ss20051@nyu.edu
