"""Summarize all saved eval runs into one comparison table."""
import json
from collections import defaultdict
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent / "results"
MODES = ("single_no_dictionary", "single_with_dictionary", "multi")
HEADERS = {"single_no_dictionary": "single, no dict",
           "single_with_dictionary": "single, with dict",
           "multi": "multi-agent"}


def mode_of(filename: str) -> str:
    if "multi" in filename:
        return "multi"
    if "no_dictionary" in filename:
        return "single_no_dictionary"
    return "single_with_dictionary"  # older files (before the switch) used the dictionary


stats = defaultdict(lambda: {m: [0, 0] for m in MODES})  # [passes, runs]
agg = {m: {"files": 0, "latency": [], "tokens": [], "sql": [0, 0]} for m in MODES}
meta = {}

for path in sorted(RESULTS_DIR.glob("run_*.json")):
    mode = mode_of(path.name)
    agg[mode]["files"] += 1
    for r in json.loads(path.read_text(encoding="utf-8")):
        if r["status"] not in ("PASS", "FAIL"):
            continue  # skip errors, they are not scored
        meta[r["id"]] = (r["difficulty"], r["question"])
        entry = stats[r["id"]][mode]
        entry[1] += 1
        if r["status"] == "PASS":
            entry[0] += 1
        if r.get("latency_s"):
            agg[mode]["latency"].append(r["latency_s"])
        if r.get("total_tokens"):
            agg[mode]["tokens"].append(r["total_tokens"])
        if r.get("sql_consistent") is not None:
            agg[mode]["sql"][1] += 1
            agg[mode]["sql"][0] += 1 if r["sql_consistent"] else 0


def fmt(entry):
    return f"{entry[0]}/{entry[1]}" if entry[1] else "-"


def rate(entry):
    return entry[0] / entry[1] if entry[1] else None


lines = ["| id | difficulty | question | " + " | ".join(HEADERS[m] for m in MODES) + " |",
         "|---|---|---|" + "---|" * len(MODES)]
for qid in sorted(stats):
    difficulty, question = meta[qid]
    rates = [rate(stats[qid][m]) for m in MODES if rate(stats[qid][m]) is not None]
    differs = len(set(rates)) > 1
    cells = [fmt(stats[qid][m]) for m in MODES]
    lines.append(f"| {qid} | {difficulty} | {question[:50]} | " + " | ".join(cells)
                 + (" (differs)" if differs else "") + " |")


def overall(mode):
    rates = [rate(stats[q][mode]) for q in stats if rate(stats[q][mode]) is not None]
    return (sum(rates) / len(rates)) if rates else None


def avg(values, digits=1):
    return f"{sum(values) / len(values):.{digits}f}" if values else "-"


lines += ["", "| mode | result files | avg pass rate | avg latency (s) | avg tokens | SQL shown = SQL run |",
          "|---|---|---|---|---|---|"]
for m in MODES:
    acc = overall(m)
    sql = agg[m]["sql"]
    lines.append(f"| {HEADERS[m]} | {agg[m]['files']} | "
                 f"{'-' if acc is None else f'{100 * acc:.0f}%'} | "
                 f"{avg(agg[m]['latency'])} | {avg(agg[m]['tokens'], 0)} | "
                 f"{fmt(sql)} |")

report = "\n".join(lines)
print(report)
(RESULTS_DIR / "SUMMARY.md").write_text(report + "\n", encoding="utf-8")
print("\nSaved evals/results/SUMMARY.md")