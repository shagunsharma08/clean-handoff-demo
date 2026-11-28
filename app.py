import streamlit as st
from brief import load_data, build_brief
from extract import load_cached

st.set_page_config(page_title="Clean Handoff Demo", layout="wide")

data = load_data()
scenarios = {f"{s['id']}: {s['title']}": s for s in data["scenarios"]}
QUESTIONS = data["required_details"]
FIELD_LABELS = {
    "possession": "Your card",
    "merchant_recognized": "The merchant",
    "shared_details": "Sharing your card details",
    "first_noticed": "When you noticed",
}

st.title("Clean Handoff")
st.caption("Chat-to-agent handoff for an unrecognized debit-card charge. "
           "All customers, transactions and chats are fictional. No real actions are taken.")

choice = st.selectbox("Test scenario", list(scenarios))
scenario = scenarios[choice]
st.write(f"**What this tests:** {scenario['what_it_tests']}")

mode = st.radio("Who reads the chat?",
                ["AI extraction (Gemini, saved results)", "Hand-labeled (slice 1 baseline)"],
                horizontal=True)
extraction = None
if mode.startswith("AI"):
    extraction = load_cached(scenario["id"])
    if extraction is None:
        st.warning("No saved AI results for this scenario yet. Run `python extract.py` first. "
                   "Showing the hand-labeled version.")

# Customer review state is kept per scenario and per mode
state_key = f"review_{scenario['id']}_{'ai' if extraction else 'hand'}"
review = st.session_state.get(state_key)  # None until the customer confirms
brief = build_brief(scenario, data, extraction, edits=review["edits"] if review else [])
unedited = build_brief(scenario, data, extraction, edits=[])
cust = data["customer"]

chat_col, right_col = st.columns([2, 3], gap="large")

with chat_col:
    st.subheader("Chat transcript")
    for m in scenario["chat"]:
        who = "user" if m["speaker"] == "customer" else "assistant"
        with st.chat_message(who):
            st.markdown(f"`{m['id']}` {m['text']}")

preview_tab, brief_tab = right_col.tabs(["Step 1 · Customer preview", "Step 2 · Agent brief"])

# ---------- Step 1: what the customer sees before transfer (R4) ----------
with preview_tab:
    st.subheader("Before we connect you")
    st.write("Here's what we'll share with the specialist, so you don't have to repeat yourself. "
             "Please check it and fix anything that's wrong.")

    txn = unedited["transaction"]
    with st.container(border=True):
        st.markdown("**The charge you're asking about**")
        if txn:
            st.markdown(f"{txn['merchant']} · ${txn['amount']:.2f} · {txn['date']}")
            st.caption("From your account records. If this isn't the right charge, tell the specialist.")
        else:
            st.markdown("We couldn't tell which charge you meant. The specialist will confirm it with you.")

    st.markdown("**What you told us**")
    if not unedited["statements"]:
        st.caption("You haven't told us any details yet. The specialist will ask.")
    hint = {e["field"]: e["new_value"] for e in scenario["edits"]}
    new_values = {}
    for s in unedited["statements"]:
        label = FIELD_LABELS.get(s["field"], s["field"])
        current = review["values"].get(s["field"], s["value"]) if review else s["value"]
        new_values[s["field"]] = st.text_input(f"{label}  [{s['source']}]", value=current,
                                               key=f"{state_key}_{s['field']}")
        if s["field"] in hint and not review:
            st.caption(f"Demo tip: in this scenario, Jordan corrects this to: "
                       f"\"{hint[s['field']]}\"")

    st.markdown("**What's happened so far**")
    case = unedited["case_system"]
    if case["dispute_opened"]:
        st.markdown(f"- A dispute is open: case {case['case_id']}.")
    else:
        st.markdown("- A dispute has **not been opened yet**. The specialist will open it if needed.")
    if any(p["warning"] for p in unedited["promises"]):
        st.markdown("- Earlier in this chat we said a dispute or credit was set up. "
                    "We can't confirm that yet, so the specialist will check and update you.")

    if st.button("Looks right, connect me", type="primary", key=f"{state_key}_confirm"):
        originals = {s["field"]: s["value"] for s in unedited["statements"]}
        edits = [{"field": f, "new_value": v.strip(), "source": "customer preview"}
                 for f, v in new_values.items() if v.strip() and v.strip() != originals[f]]
        st.session_state[state_key] = {"edits": edits, "values": new_values}
        st.rerun()

    if review:
        n = len(review["edits"])
        st.success(f"Confirmed{f' with {n} correction' + ('s' if n != 1 else '') if n else ''}. "
                   "Open Step 2 to see what the specialist receives.")
        if st.button("Reset this preview", key=f"{state_key}_reset"):
            del st.session_state[state_key]
            st.rerun()

# ---------- Step 2: what the agent sees ----------
with brief_tab:
    st.subheader("Agent brief")
    st.caption(f"{cust['name']} · {cust['account']} · {cust['card']}")
    if extraction:
        st.caption(f"Customer facts and promises extracted by {extraction['model']}. "
                   "Transaction matched to bank records by code, not by the AI.")
    if review:
        n = len(review["edits"])
        st.success(f"Customer reviewed this summary before transfer ({n} correction"
                   f"{'s' if n != 1 else ''}).")
    else:
        st.info("Customer has not reviewed the summary yet (Step 1).")

    txn = brief["transaction"]
    st.markdown("**Disputed transaction** · source: bank records")
    if txn is None:
        st.error("Could not identify one transaction from what the customer said. "
                 "Agent must confirm which charge with the customer.")
        for t in brief["unmatched_candidates"]:
            st.markdown(f"- Possible: {t['merchant']} ${t['amount']:.2f} on {t['date']} ({t['id']})")
    else:
        with st.container(border=True):
            st.markdown(f"#### {txn['merchant']}")  # full name on its own line (fix for D1)
            b, c, d = st.columns(3)
            b.metric("Amount", f"${txn['amount']:.2f}")
            c.metric("Date", txn["date"])
            d.metric("Record ID", txn["id"])
            st.caption("Identified from the customer's own description in chat")
            for s in brief["similar"]:
                st.info(f"Similar charge exists: {s['merchant']} ${s['amount']:.2f} on "
                        f"{s['date']} ({s['id']}). Not the one the customer identified.")

    if brief["conflicts"]:
        st.markdown("**Conflicts** · agent to confirm")
        for c in brief["conflicts"]:
            st.warning(f"CONFLICT on {c['field']}: customer says {c['customer_says']} "
                       f"[{c['source']}], bank record says {c['record_says']}. "
                       "Record not changed.")

    st.markdown("**What the customer told us** · unverified")
    if not brief["statements"]:
        st.caption("Nothing reported yet.")
    for s in brief["statements"]:
        if s.get("edited_by_customer"):
            st.markdown(f"- **Edited by customer:** {s['value']} `[customer preview]`")
            st.caption(f"Originally in chat: \"{s['original_value']}\" [{s['original_source']}]")
        else:
            st.markdown(f"- **Customer says:** {s['value']} `[{s['source']}]`")

    st.markdown("**Promises made**")
    if not brief["promises"]:
        st.caption("No promises found.")
    for p in brief["promises"]:
        st.markdown(f"- {p.get('by', 'Bot')}: {p['text']} `[{p['source']}]`")
        if p["warning"]:
            st.error(f"WARNING: {p['warning']}")

    case = brief["case_system"]
    status = f"Dispute opened, case {case['case_id']}" if case["dispute_opened"] else "No dispute opened yet"
    st.markdown(f"**Case status** · source: case system: {status}")

    st.markdown("**Still to ask** · legitimate questions")
    if brief["missing"]:
        for q in brief["missing"]:
            st.markdown(f"- NOT YET ASKED: {q}")
    else:
        st.caption("All required details were given. Nothing needs to be asked again.")

    if extraction and extraction["dropped"]:
        with st.expander(f"AI output removed by safety checks ({len(extraction['dropped'])})"):
            for d in extraction["dropped"]:
                st.write(d["reason"], d["item"])
