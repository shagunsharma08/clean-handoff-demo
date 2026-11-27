import streamlit as st
from brief import load_data, build_brief
from extract import load_cached

st.set_page_config(page_title="Clean Handoff Demo", layout="wide")

data = load_data()
scenarios = {f"{s['id']}: {s['title']}": s for s in data["scenarios"]}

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

brief = build_brief(scenario, data, extraction)
cust = data["customer"]
chat_col, brief_col = st.columns([2, 3], gap="large")

with chat_col:
    st.subheader("Chat transcript")
    for m in scenario["chat"]:
        who = "user" if m["speaker"] == "customer" else "assistant"
        with st.chat_message(who):
            st.markdown(f"`{m['id']}` {m['text']}")

with brief_col:
    st.subheader("Agent brief")
    st.caption(f"{cust['name']} · {cust['account']} · {cust['card']}")
    if extraction:
        st.caption(f"Customer facts and promises extracted by {extraction['model']}. "
                   "Transaction matched to bank records by code, not by the AI.")

    txn = brief["transaction"]
    st.markdown("**Disputed transaction** · source: bank records")
    if txn is None:
        st.error("Could not identify one transaction from what the customer said. "
                 "Agent must confirm which charge with the customer.")
        for t in brief["unmatched_candidates"]:
            st.markdown(f"- Possible: {t['merchant']} ${t['amount']:.2f} on {t['date']} ({t['id']})")
    else:
        with st.container(border=True):
            a, b, c, d = st.columns(4)
            a.metric("Merchant", txn["merchant"])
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
        label = "Edited by customer" if s.get("edited_by_customer") else "Customer says"
        st.markdown(f"- **{label}:** {s['value']} `[{s['source']}]`")
        if s.get("edited_by_customer"):
            st.caption(f"Original in chat: \"{s['original_value']}\" [{s['original_source']}]")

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
