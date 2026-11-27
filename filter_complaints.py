import glob
import pandas as pd

files = glob.glob("data/*.csv")
print("Files found:", files)

CHAT_WORDS = r"\bchat|\bbot\b|virtual assistant|automated assistant"
FRAUD_WORDS = (r"unauthori[sz]ed|did not authori[sz]e|didn't authori[sz]e|"
               r"didn't make|did not make|don't recognize|do not recognize|fraud|dispute")

matches = []
total_with_story = 0

for f in files:
    header = pd.read_csv(f, nrows=0).columns
    story_col = next(c for c in header if "narrative" in c.lower())
    wanted = ["Date received", "Product", "Sub-product", "Issue",
              "Sub-issue", "Company", "Complaint ID"]
    keep = [c for c in header if c in wanted] + [story_col]
    for chunk in pd.read_csv(f, usecols=keep, dtype=str, chunksize=100_000):
        chunk = chunk[chunk[story_col].notna()]
        total_with_story += len(chunk)
        hit = chunk[
            chunk["Product"].str.contains("checking|savings|debit|prepaid", case=False, na=False)
            & chunk[story_col].str.contains(CHAT_WORDS, case=False, regex=True, na=False)
            & chunk[story_col].str.contains(FRAUD_WORDS, case=False, regex=True, na=False)
        ]
        matches.append(hit.rename(columns={story_col: "Narrative"}))

results = pd.concat(matches, ignore_index=True)
print(f"Complaints with a written story: {total_with_story:,}")
print(f"Matches (bank account + chat + unrecognized charge): {len(results):,}")

results.to_csv("chat_dispute_complaints.csv", index=False)
sample = results.sample(n=min(25, len(results)), random_state=42)
with open("sample_to_read.md", "w") as out:
    for _, r in sample.iterrows():
        out.write(f"## Complaint {r.get('Complaint ID', '')} ({r.get('Date received', '')})\n")
        out.write(f"**Product:** {r.get('Product', '')} | **Issue:** {r.get('Issue', '')}\n\n")
        out.write(f"{r['Narrative']}\n\n---\n\n")
print("Saved: chat_dispute_complaints.csv and sample_to_read.md")
