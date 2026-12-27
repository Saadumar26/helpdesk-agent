import csv
import sys
import time

sys.path.insert(0, ".")
from rag import ask

with open("eval/test_questions.csv", newline="") as f:
    rows = list(csv.DictReader(f))

for i, row in enumerate(rows, 1):
    answer, sources = ask(row["question"])
    row["answer"] = answer
    row["retrieved"] = " ".join(sources)
    row["right_source"] = "" if row["source"] == "none" else row["source"] + ".pdf" in sources
    row["pass"] = ""
    print(f"\n{i}. {row['question']}")
    print(f"   Expected: {row['expected_answer']}")
    print(f"   Got: {answer}")
    time.sleep(8)  # free tier rate limit

with open("eval/results.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print("\nSaved: eval/results.csv")