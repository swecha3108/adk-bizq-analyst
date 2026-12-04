"""Summarize all saved eval runs into one comparison table."""
import json
from collections import defaultdict
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent / "results"
MODES = ("with_dictionary", "no_dictionary")


def mode_of(filename: str) -> str:
    if "no_dictionary" in filename:
        return "no_dictionary"
    return "with_dictionary"  # older files (before the switch) used the dictionary


stats = defaultdict(lambda: {m: [0, 0] for m in MODES})  # [passes, runs]
meta = {}
files_used = []

for path in sorted(RESULTS_DIR.glob("run_*.json")):
    files_used.append(path.name)
    mode = mode_of(path.name)
    for r in json.loads(path.read_text(encoding="utf-8")):
        if r["status"] not in ("PASS", "FAIL"):
            continue  # skip errors, they are not scored
        meta[r["id"]] = (r["difficulty"], r["question"])
        entry = stats[r["id"]][mode]
        entry[1] += 1
        if r["status"] == "PASS":
            entry[0] += 1


def fmt(entry):
    return f"{entry[0]}/{entry[1]}" if entry[1] else "-"


def rate(entry):
    return entry[0] / entry[1] if entry[1] else None


lines = [
    "| id | difficulty | question | with dictionary | without dictionary |",
    "|---|---|---|---|---|",
]
for qid in sorted(stats):
    difficulty, question = meta[qid]
    w, n = stats[qid]["with_dictionary"], stats[qid]["no_dictionary"]
    differs = rate(w) is not None and rate(n) is not None and rate(w) != rate(n)
    lines.append(f"| {qid} | {difficulty} | {question[:50]} | {fmt(w)} | "
                 f"{fmt(n)}{' (differs)' if differs else ''} |")


def overall(mode):
    rates = [rate(stats[q][mode]) for q in stats if rate(stats[q][mode]) is not None]
    return (sum(rates) / len(rates) if rates else 0.0), len(rates)


lines.append("")
for mode in MODES:
    acc, count = overall(mode)
    lines.append(f"- **{mode}**: {100 * acc:.0f}% average pass rate over {count} questions")
lines.append(f"- Result files used: {len(files_used)}")

report = "\n".join(lines)
print(report)
(RESULTS_DIR / "SUMMARY.md").write_text(report + "\n", encoding="utf-8")
print("\nSaved evals/results/SUMMARY.md")