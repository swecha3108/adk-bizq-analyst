"""Print one question's saved result. Usage: python evals\\show_result.py <results file> <question id>"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

path, qid = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as f:
    data = json.load(f)

for r in data:
    if r["id"] == qid:
        print("STATUS:", r["status"])
        print("QUESTION:", r["question"])
        print("MISSING VALUES:", r.get("missing_values"))
        print("REFERENCE ROWS:", r.get("reference_rows"))
        for call in r["tool_calls"]:
            print("TOOL CALL:", call["name"], call["args"])
        print("\nANSWER:\n" + r["final_text"])