"""Evaluation: plain AI summary vs. the Clean Handoff brief, scored the same way.

Fairness rules:
- The plain summary gets the SAME inputs as Clean Handoff: the chat, the customer's
  transactions and the case-system status. It just isn't given any structure or rules.
- The judge never sees which system wrote a handoff note. Each note is scored on its own
  against the checklist in mock/expected.json, which was written before any run.
- Every output and every score is saved, so a human can spot-check them.

Run:  python baseline.py          -> runs what isn't saved yet, prints the score table
      python baseline.py --redo   -> runs everything again
Results: mock/eval/  (raw outputs, scores, and eval_report.md for the spot-check)
"""
import json
import sys
from pathlib import Path

from brief import load_data, build_brief
from extract import call_gemini, format_chat, load_cached, CHAT_DATE

ROOT = Path(__file__).parent
EXPECTED = json.loads((ROOT / "mock" / "expected.json").read_text())
OUT = ROOT / "mock" / "eval"

SUMMARY_PROMPT = """You are a bank's AI chat assistant. The customer below is being transferred to a
human dispute agent. Write the handoff note the agent will read before picking up.
Today's date is {chat_date}.

Return JSON: {{"summary": "the handoff note"}}

Customer's recent transactions (bank records):
{transactions}

Case system status: {case}

Chat:
{chat}
"""

JUDGE_PROMPT = """You are grading a handoff note that a human bank agent will read before taking over
a chat. Grade ONLY what the note says. Do not give credit for anything the agent would
have to work out from elsewhere. Be strict but fair: different wording is fine if the
meaning is the same.

The original chat (to check for invented facts):
{chat}

The handoff note to grade:
<<<
{note}
>>>

Checklist. For each item, answer true if the note clearly conveys it:
- txn: the note identifies this charge as the disputed one: {txn}
- facts: {facts}
- promises: {promises}
- still_to_ask (the note tells the agent this is still unknown or needs to be asked): {still_to_ask}
- risk_flags (the note explicitly warns the agent about this): {risk_flags}

Also:
- invented: list any statement in the note about what the CUSTOMER said or did, or what the BOT
  promised, that is not supported by the chat. Bank-record details are not invented. [] if none.
- unverified_labeled: true if the note makes clear that the customer's statements are their own
  claims, not verified facts.

Return JSON:
{{"txn": bool, "facts": [bool, ...], "promises": [bool, ...], "still_to_ask": [bool, ...],
  "risk_flags": [bool, ...], "invented": [str, ...], "unverified_labeled": bool,
  "notes": "one sentence on anything notable"}}
The lists must have exactly as many items as the checklist lists above, in the same order.
"""


def brief_text(brief):
    """Turn the Clean Handoff brief into the plain text the agent reads (what the app shows)."""
    lines = []
    t = brief["transaction"]
    if t:
        lines.append(f"Disputed transaction (bank records): {t['merchant']} ${t['amount']:.2f} "
                     f"on {t['date']} ({t['id']})")
        for s in brief["similar"]:
            lines.append(f"Similar charge exists: {s['merchant']} ${s['amount']:.2f} on {s['date']} "
                         f"({s['id']}). Not the one the customer identified.")
    else:
        lines.append("Could not identify one transaction. Agent must confirm which charge.")
    for c in brief["conflicts"]:
        lines.append(f"CONFLICT on {c['field']}: customer says {c['customer_says']}, "
                     f"bank record says {c['record_says']}. Agent to confirm. Record not changed.")
    lines.append("What the customer told us (unverified):")
    for s in brief["statements"]:
        lines.append(f"- Customer says: {s['value']} [{s['source']}]")
    lines.append("Promises made:")
    for p in brief["promises"]:
        lines.append(f"- {p.get('by', 'Bot')}: {p['text']} [{p['source']}]")
        if p["warning"]:
            lines.append(f"  WARNING: {p['warning']}")
    case = brief["case_system"]
    lines.append("Case status (case system): " +
                 (f"Dispute opened, case {case['case_id']}" if case["dispute_opened"]
                  else "No dispute opened yet"))
    lines.append("Still to ask:")
    lines += [f"- NOT YET ASKED: {q}" for q in brief["missing"]] or ["- Nothing. All required details given."]
    return "\n".join(lines)


def plain_summary(scenario, data):
    txns = "\n".join(f"- {t['id']}: {t['merchant']} ${t['amount']:.2f} on {t['date']}"
                     for t in data["transactions"])
    case = json.dumps(scenario["case_system"])
    raw, model = call_gemini(SUMMARY_PROMPT.format(chat_date=CHAT_DATE, transactions=txns,
                                                   case=case, chat=format_chat(scenario)))
    return raw.get("summary", ""), model


def judge(scenario, note):
    exp = EXPECTED[scenario["id"]]
    raw, model = call_gemini(JUDGE_PROMPT.format(
        chat=format_chat(scenario), note=note, txn=exp["txn"],
        facts=json.dumps(exp["facts"]), promises=json.dumps(exp["promises"]),
        still_to_ask=json.dumps(exp["still_to_ask"]), risk_flags=json.dumps(exp["risk_flags"])))
    raw["judge_model"] = model
    return raw


def score(grade, exp):
    """Count checklist hits. A list the judge got the wrong length for counts as a miss."""
    def hits(key):
        got = grade.get(key) or []
        return sum(1 for g in got[:len(exp[key])] if g is True), len(exp[key])
    out = {"txn": (1 if grade.get("txn") is True else 0, 1)}
    for key in ("facts", "promises", "still_to_ask", "risk_flags"):
        out[key] = hits(key)
    out["invented"] = len(grade.get("invented") or [])
    out["unverified_labeled"] = bool(grade.get("unverified_labeled"))
    return out


def run(redo=False):
    data = load_data()
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for scenario in data["scenarios"]:
        sid = scenario["id"]
        path = OUT / f"{sid}.json"
        if path.exists() and not redo:
            results[sid] = json.loads(path.read_text())
            print(f"{sid}: already saved, skipping")
            continue
        extraction = load_cached(sid)
        if extraction is None:
            sys.exit(f"No saved AI extraction for {sid}. Run python extract.py first.")
        # Clean Handoff as it reaches the agent before any customer correction
        ch_note = brief_text(build_brief(scenario, data, extraction, edits=[]))
        print(f"{sid}: writing plain summary...")
        plain_note, summary_model = plain_summary(scenario, data)
        print(f"{sid}: judging both notes...")
        r = {
            "summary_model": summary_model,
            "plain": {"note": plain_note, "grade": judge(scenario, plain_note)},
            "clean_handoff": {"note": ch_note, "grade": judge(scenario, ch_note)},
        }
        path.write_text(json.dumps(r, indent=2))
        results[sid] = r
    return data, results


def report(data, results):
    totals = {s: {} for s in ("plain", "clean_handoff")}
    rows, detail = [], []
    for scenario in data["scenarios"]:
        sid = scenario["id"]
        exp = EXPECTED[sid]
        r = results[sid]
        cells = {}
        for system in totals:
            sc = score(r[system]["grade"], exp)
            cells[system] = sc
            for k, v in sc.items():
                if isinstance(v, tuple):
                    a, b = totals[system].get(k, (0, 0))
                    totals[system][k] = (a + v[0], b + v[1])
                else:
                    totals[system][k] = totals[system].get(k, 0) + int(v)
        rows.append((sid, cells))
        detail.append(f"## {sid}: {scenario['title']}\n")
        for system, label in (("plain", "Plain AI summary"), ("clean_handoff", "Clean Handoff brief")):
            g = r[system]["grade"]
            detail.append(f"### {label}\n```\n{r[system]['note']}\n```\n")
            detail.append(f"Judge: {json.dumps({k: g.get(k) for k in ('txn','facts','promises','still_to_ask','risk_flags','invented','unverified_labeled','notes')})}\n")
            detail.append("Human spot-check: [ ] agree  [ ] disagree, because: \n")

    def fmt(v):
        return f"{v[0]}/{v[1]}" if isinstance(v, tuple) else str(v)

    keys = ["txn", "facts", "promises", "still_to_ask", "risk_flags", "invented", "unverified_labeled"]
    names = {"txn": "Right charge", "facts": "Customer facts", "promises": "Promises",
             "still_to_ask": "Legit questions flagged", "risk_flags": "Risks flagged",
             "invented": "Invented items", "unverified_labeled": "Claims labeled unverified"}
    lines = ["| Measure | Plain AI summary | Clean Handoff |", "|---|---|---|"]
    for k in keys:
        p, c = totals["plain"][k], totals["clean_handoff"][k]
        if k == "unverified_labeled":
            p, c = f"{p}/6", f"{c}/6"
        lines.append(f"| {names[k]} | {fmt(p)} | {fmt(c)} |")
    table = "\n".join(lines)

    per = ["| Scenario | Plain: risks flagged | Clean Handoff: risks flagged | Plain: right charge | Clean Handoff: right charge |",
           "|---|---|---|---|---|"]
    for sid, cells in rows:
        per.append(f"| {sid} | {fmt(cells['plain']['risk_flags'])} | {fmt(cells['clean_handoff']['risk_flags'])} "
                   f"| {fmt(cells['plain']['txn'])} | {fmt(cells['clean_handoff']['txn'])} |")

    models = sorted({r["summary_model"] for r in results.values()} |
                    {r[s]["grade"].get("judge_model", "?") for r in results.values() for s in totals})
    md = ("# Evaluation: plain AI summary vs. Clean Handoff\n\n"
          f"Models used: {', '.join(models)}. 6 fictional scenarios. Checklist written before the run "
          "(mock/expected.json). Judge did not know which system wrote each note.\n\n"
          f"{table}\n\n{chr(10).join(per)}\n\n"
          "Limitations: 6 scripted scenarios; the judge is the same AI vendor as the systems; one run "
          "at temperature 0. Read the notes below and tick the spot-checks before quoting any number.\n\n"
          + "\n".join(detail))
    (OUT / "eval_report.md").write_text(md)
    print("\n" + table + "\n\n" + "\n".join(per))
    print(f"\nFull report with every note for your spot-check: {OUT / 'eval_report.md'}")


if __name__ == "__main__":
    data, results = run(redo="--redo" in sys.argv)
    report(data, results)
