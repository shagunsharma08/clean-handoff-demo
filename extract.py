"""Slice 2: Gemini reads the chat and extracts facts and promises.

The AI only extracts what people SAID. It never decides which bank record
is disputed, never changes record fields, and every item it returns must
point to a real chat message, or it is dropped (R8).

Run:  python extract.py         -> extracts scenarios not yet saved, into mock/ai_cache/
      python extract.py --redo  -> runs all 6 again
"""
import json
import os
import sys
from pathlib import Path

from brief import load_data

CACHE_DIR = Path(__file__).parent / "mock" / "ai_cache"
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
# If the main model is busy or unavailable, try these free-tier models in order
FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
RETRIES_PER_MODEL = 3
WAIT_SECONDS = 20
CHAT_DATE = "2026-11-24 (Tuesday)"  # fictional "today" for resolving words like "Monday"

PROMPT = """You are helping hand off a bank customer from an AI chat to a human agent.
Read the chat and extract ONLY what was explicitly said. Never guess or add facts.
Today's date is {chat_date}. Convert relative dates ("Monday", "yesterday") to YYYY-MM-DD.

Return JSON with exactly these keys:
{{
  "disputed_charge_as_described": {{"merchant": str or null, "amount": number or null,
                                    "date": "YYYY-MM-DD" or null, "source": message id}},
  "customer_statements": [{{"field": one of {fields}, "value": short plain summary, "source": message id}}],
  "customer_claims_about_txn": {{"date": {{"value": "YYYY-MM-DD", "label": the customer's own words, "source": message id}}}}
       (include "date" ONLY if the customer themselves stated when the charge happened; otherwise {{}}),
  "promises": [{{"by": "Bot", "text": short summary, "source": message id,
                "type": one of ["transfer", "follow_up", "dispute_opened", "credit", "other"]}}]
}}

Rules:
- customer_statements come only from customer messages; promises only from bot messages.
- For "disputed_charge_as_described", use the charge the customer finally identified as theirs to dispute,
  including any choice they made between options the bot offered.
- If the customer never answered a field, leave it out. Do not write "unknown".
- A promise is any commitment by the bot (to transfer, follow up, open a dispute, give credit).

Chat:
{chat}
"""


def format_chat(scenario):
    return "\n".join(f"[{m['id']}] {m['speaker']}: {m['text']}" for m in scenario["chat"])


def call_gemini(prompt):
    """Ask Gemini. Wait and retry when busy; try a lighter model if one stays unavailable.

    Returns (parsed_json, model_used).
    """
    import time
    from google import genai
    from google.genai import errors, types

    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY is not set. See the setup step in the instructions.")
    client = genai.Client(api_key=key)
    config = types.GenerateContentConfig(response_mime_type="application/json", temperature=0)

    for model in [MODEL] + FALLBACK_MODELS:
        for attempt in range(1, RETRIES_PER_MODEL + 1):
            try:
                response = client.models.generate_content(model=model, contents=prompt, config=config)
                return json.loads(response.text), model
            except errors.APIError as e:
                if e.code == 404:  # model retired or not available on this account
                    print(f"   {model} not available, trying next model")
                    break
                if e.code in (429, 500, 503) and attempt < RETRIES_PER_MODEL:
                    print(f"   {model} busy ({e.code}), waiting {WAIT_SECONDS}s "
                          f"(attempt {attempt}/{RETRIES_PER_MODEL})")
                    time.sleep(WAIT_SECONDS)
                    continue
                if e.code in (429, 500, 503):
                    print(f"   {model} still busy, trying next model")
                    break
                raise
    sys.exit("All models busy right now. Wait a few minutes and run again; "
             "finished scenarios are saved and will be skipped.")


def validate(raw, scenario, allowed_fields, model=MODEL):
    """Keep only items whose source is a real message from the right speaker (R8)."""
    speaker = {m["id"]: m["speaker"] for m in scenario["chat"]}
    dropped = []

    def ok(item, who, label):
        src = item.get("source") if isinstance(item, dict) else None
        if speaker.get(src) != who:
            dropped.append({"item": item, "reason": f"{label}: source '{src}' is not a {who} message"})
            return False
        return True

    statements = []
    for s in raw.get("customer_statements", []):
        if not ok(s, "customer", "statement"):
            continue
        if s.get("field") not in allowed_fields:
            dropped.append({"item": s, "reason": "unknown field"})
            continue
        statements.append(s)
    promises = [p for p in raw.get("promises", []) if ok(p, "bot", "promise")]
    claims = {k: v for k, v in (raw.get("customer_claims_about_txn") or {}).items()
              if k == "date" and ok(v, "customer", "claim")}
    described = raw.get("disputed_charge_as_described") or {}
    return {
        "disputed_charge_as_described": described,
        "customer_statements": statements,
        "customer_claims_about_txn": claims,
        "promises": promises,
        "dropped": dropped,
        "model": model,
    }


def extract(scenario, data):
    fields = list(data["required_details"])
    prompt = PROMPT.format(chat_date=CHAT_DATE, fields=fields, chat=format_chat(scenario))
    raw, model_used = call_gemini(prompt)
    return validate(raw, scenario, fields, model_used)


def load_cached(scenario_id):
    path = CACHE_DIR / f"{scenario_id}.json"
    return json.loads(path.read_text()) if path.exists() else None


if __name__ == "__main__":
    data = load_data()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    redo = "--redo" in sys.argv
    for scenario in data["scenarios"]:
        if not redo and load_cached(scenario["id"]):
            print(f"{scenario['id']}: already saved, skipping (use --redo to run again)")
            continue
        result = extract(scenario, data)
        (CACHE_DIR / f"{scenario['id']}.json").write_text(json.dumps(result, indent=2))
        print(f"{scenario['id']}: {len(result['customer_statements'])} statements, "
              f"{len(result['promises'])} promises, {len(result['dropped'])} dropped")
    print(f"Saved to {CACHE_DIR}")
