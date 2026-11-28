"""Builds the agent brief from a scenario using plain rules (no AI).

Slice 1: customer statements and promises are hand-labeled in the scenario
file. In slice 2, Gemini will extract them from the chat instead, and this
same code will check and display them.
"""
import json
from datetime import date
from pathlib import Path

DATA_FILE = Path(__file__).parent / "mock" / "scenarios.json"


def load_data():
    return json.loads(DATA_FILE.read_text())


def find_transaction(transactions, txn_id):
    """System record lookup. The brief never invents or edits these fields (R1)."""
    return next((t for t in transactions if t["id"] == txn_id), None)


def similar_transactions(transactions, txn):
    """Other charges with the same merchant and amount (R7)."""
    return [t for t in transactions
            if t["id"] != txn["id"]
            and t["merchant"] == txn["merchant"]
            and t["amount"] == txn["amount"]]


def apply_edits(statements, edits):
    """Customer edits replace what the customer reports, but the original is kept (R4)."""
    result = [dict(s) for s in statements]
    for edit in edits:
        for s in result:
            if s["field"] == edit["field"]:
                s["original_value"] = s["value"]
                s["original_source"] = s["source"]
                s["value"] = edit["new_value"]
                s["source"] = edit["source"]
                s["edited_by_customer"] = True
    return result


def find_conflicts(txn, claims):
    """Compare what the customer said with the system record; never auto-resolve (R5)."""
    conflicts = []
    for field, claim in claims.items():
        record_value = str(txn.get(field))
        if str(claim["value"]) != record_value:
            if field == "date":
                record_value += f" ({date.fromisoformat(txn['date']).strftime('%A')})"
            conflicts.append({
                "field": field,
                "customer_says": f"{claim.get('label', claim['value'])} ({claim['value']})",
                "record_says": record_value,
                "source": claim["source"],
            })
    return conflicts


def missing_details(statements, required):
    """Required details nobody has asked or answered yet (R6)."""
    answered = {s["field"] for s in statements}
    return [question for field, question in required.items() if field not in answered]


def check_promises(promises, case_system):
    """Flag promises that the case system doesn't back up (R3, R9)."""
    checked = []
    for p in promises:
        p = dict(p)
        p["warning"] = None
        if p.get("type") in ("dispute_opened", "credit") and not case_system["dispute_opened"]:
            p["warning"] = "Promise made, but no dispute case exists in the system"
        checked.append(p)
    return checked


def match_transaction(transactions, described):
    """Code (not AI) matches the customer's description to bank records (R1, R7).

    Returns (transaction, candidates). If more than one record fits and the
    customer's choice doesn't narrow it down, transaction is None: the agent asks.
    """
    merchant = (described.get("merchant") or "").lower()
    amount = described.get("amount")
    candidates = [t for t in transactions
                  if (not merchant or merchant in t["merchant"].lower()
                      or t["merchant"].lower() in merchant)
                  and (amount is None or abs(t["amount"] - float(amount)) < 0.01)]
    if described.get("date") and len(candidates) > 1:
        narrowed = [t for t in candidates if t["date"] == described["date"]]
        if len(narrowed) == 1:
            return narrowed[0], candidates
    if len(candidates) == 1:
        return candidates[0], candidates
    return None, candidates


def build_brief(scenario, data, extraction=None, edits=None):
    """extraction=None uses the hand-labeled scenario (slice 1); otherwise AI output (slice 2).

    edits: corrections the customer made in the preview (slice 3).
    None falls back to the scenario's scripted edits.
    """
    if extraction is None:
        txn = find_transaction(data["transactions"], scenario["selected_txn"])
        statements_in = scenario["customer_statements"]
        claims = scenario["customer_claims_about_txn"]
        promises = scenario["promises"]
        unmatched = []
    else:
        txn, unmatched = match_transaction(data["transactions"],
                                           extraction["disputed_charge_as_described"])
        statements_in = extraction["customer_statements"]
        claims = extraction["customer_claims_about_txn"]
        promises = extraction["promises"]
        # A claimed date that doesn't match is a conflict, so don't let it block the match
        if txn is None and claims.get("date") and len(unmatched) == 1:
            txn = unmatched[0]

    statements = apply_edits(statements_in, scenario["edits"] if edits is None else edits)
    return {
        "transaction": txn,
        "unmatched_candidates": unmatched if txn is None else [],
        "similar": similar_transactions(data["transactions"], txn) if txn else [],
        "statements": statements,
        "conflicts": find_conflicts(txn, claims) if txn else [],
        "missing": missing_details(statements, data["required_details"]),
        "promises": check_promises(promises, scenario["case_system"]),
        "case_system": scenario["case_system"],
    }
