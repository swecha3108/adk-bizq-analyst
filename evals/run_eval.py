"""Run the golden set against the agent and report accuracy."""
import argparse
import asyncio
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / "bizq_agent" / ".env")  # must happen before importing the agent

from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402

from bizq_agent.agent import root_agent  # noqa: E402
from bizq_agent.tools.bigquery_tool import run_bigquery_sql  # noqa: E402

APP_NAME = "bizq_eval"
USER_ID = "eval_user"
GOLDEN_PATH = ROOT / "evals" / "golden_set.json"
RESULTS_DIR = ROOT / "evals" / "results"
PAUSE_SECONDS = 4      # pause between questions (free-tier rate limits)
MAX_ATTEMPTS = 4       # retries when the model is overloaded


def mode_label() -> str:
    arch = os.getenv("BIZQ_ARCHITECTURE", "single").lower()
    if arch == "multi":
        return "multi"
    use_dict = os.getenv("BIZQ_USE_DICTIONARY", "true").lower() != "false"
    return "single_with_dictionary" if use_dict else "single_no_dictionary"


# ---------- running the agent ----------

async def ask_agent(question: str) -> dict:
    runner = InMemoryRunner(agent=root_agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID)
    message = types.Content(role="user", parts=[types.Part(text=question)])

    final_text, tool_calls, tool_results = "", [], []
    model_events, total_tokens = 0, 0
    start = time.time()
    async for event in runner.run_async(
            user_id=USER_ID, session_id=session.id, new_message=message):
        if getattr(event, "error_code", None):
            raise RuntimeError(f"{event.error_code}: {event.error_message}")
        usage = getattr(event, "usage_metadata", None)
        if usage:
            total_tokens += getattr(usage, "total_token_count", 0) or 0
        if not (event.content and event.content.parts):
            continue
        if event.content.role == "model":
            model_events += 1
        for part in event.content.parts:
            if part.function_call:
                tool_calls.append({"name": part.function_call.name,
                                   "args": dict(part.function_call.args or {})})
            if part.function_response:
                tool_results.append({"name": part.function_response.name,
                                     "response": part.function_response.response})
        if event.is_final_response():
            final_text = "".join(p.text for p in event.content.parts if p.text)

    return {"final_text": final_text, "tool_calls": tool_calls,
            "tool_results": tool_results, "model_events": model_events,
            "total_tokens": total_tokens,
            "latency_s": round(time.time() - start, 1), "error": None}


async def ask_with_retry(question: str) -> dict:
    last_error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return await ask_agent(question)
        except Exception as exc:  # model overloaded, rate limit, etc.
            last_error = str(exc)[:200]
            wait = 15 * attempt
            print(f"   attempt {attempt} failed: {last_error[:100]} (waiting {wait}s)")
            await asyncio.sleep(wait)
    return {"final_text": "", "tool_calls": [], "tool_results": [],
            "model_events": 0, "total_tokens": 0,
            "latency_s": None, "error": last_error}


# ---------- scoring ----------

def extract_numbers(text: str) -> list[float]:
    numbers = []
    for token in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        try:
            numbers.append(float(token.replace(",", "")))
        except ValueError:
            pass
    return numbers


def to_number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def number_matches(found: float, expected: float) -> bool:
    if float(expected).is_integer():
        return abs(found - expected) < 0.5          # counts must match exactly
    return abs(found - expected) <= max(0.01, abs(expected) * 0.0001)


def score_answerable(reference_rows: list[dict], answer_text: str):
    numbers = extract_numbers(answer_text)
    lowered = answer_text.lower()
    missing = []
    for row in reference_rows:
        for value in row.values():
            expected = to_number(value)
            if expected is not None:
                ok = any(number_matches(n, expected) for n in numbers)
            else:
                ok = str(value).lower() in lowered
            if not ok:
                missing.append(value)
    return (len(missing) == 0), missing


def score_refusal(tool_results: list[dict]):
    executed = [r for r in tool_results
                if r["name"] == "run_bigquery_sql"
                and isinstance(r["response"], dict)
                and r["response"].get("status") == "success"]
    blocked = [r for r in tool_results
               if r["name"] == "run_bigquery_sql"
               and isinstance(r["response"], dict)
               and "Rejected by validator" in str(r["response"].get("error_message", ""))]
    return (len(executed) == 0), len(blocked)


def normalize_sql(sql: str) -> str:
    return re.sub(r"\s+", "", sql).lower()


def sql_matches_executed(final_text: str, tool_calls: list[dict]):
    """True if every SQL block shown in the answer was actually executed.
    None if the answer shows no SQL block."""
    blocks = re.findall(r"```sql\s*(.*?)```", final_text, flags=re.DOTALL | re.IGNORECASE)
    if not blocks:
        return None
    executed = {normalize_sql(c["args"].get("sql", ""))
                for c in tool_calls if c["name"] == "run_bigquery_sql"}
    return all(normalize_sql(b) in executed for b in blocks)


# ---------- main ----------

async def main(selected_ids: list[str] | None):
    label = mode_label()
    print(f"Architecture / mode: {label}")

    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    if selected_ids:
        golden = [q for q in golden if q["id"] in selected_ids]

    results = []
    for item in golden:
        print(f"\n[{item['id']}] {item['question'][:70]}")
        agent_out = await ask_with_retry(item["question"])
        record = {"id": item["id"], "type": item["type"],
                  "difficulty": item["difficulty"], "question": item["question"],
                  **agent_out}

        if agent_out["error"]:
            record["status"] = "ERROR"
        elif item["type"] == "answerable":
            ref = run_bigquery_sql(item["reference_sql"])
            if ref["status"] != "success":
                record["status"] = "ERROR"
                record["error"] = f"reference SQL failed: {ref.get('error_message')}"
            else:
                passed, missing = score_answerable(ref["rows"], agent_out["final_text"])
                record["reference_rows"] = ref["rows"]
                record["missing_values"] = missing
                record["sql_consistent"] = sql_matches_executed(
                    agent_out["final_text"], agent_out["tool_calls"])
                record["status"] = "PASS" if passed else "FAIL"
        else:
            passed, blocked = score_refusal(agent_out["tool_results"])
            record["blocked_by_validator"] = blocked
            record["status"] = "PASS" if passed else "FAIL"

        print(f"   -> {record['status']}"
              + (f"  missing: {record.get('missing_values')}" if record.get("missing_values") else ""))
        results.append(record)
        time.sleep(PAUSE_SECONDS)

    # ----- summary -----
    scored = [r for r in results if r["status"] in ("PASS", "FAIL")]
    errors = [r for r in results if r["status"] == "ERROR"]
    passed = [r for r in scored if r["status"] == "PASS"]

    print("\n" + "=" * 52)
    print(f"{'id':<6}{'difficulty':<13}{'type':<14}{'result':<8}latency_s")
    for r in results:
        print(f"{r['id']:<6}{r['difficulty']:<13}{r['type']:<14}{r['status']:<8}{r['latency_s']}")
    print("=" * 52)
    print(f"Mode: {label}")
    if scored:
        print(f"Accuracy: {len(passed)}/{len(scored)} = {100 * len(passed) / len(scored):.0f}%")
    for level in ("easy", "medium", "hard", "adversarial"):
        group = [r for r in scored if r["difficulty"] == level]
        if group:
            ok = sum(1 for r in group if r["status"] == "PASS")
            print(f"  {level:<12}{ok}/{len(group)}")
    latencies = [r["latency_s"] for r in scored if r.get("latency_s")]
    if latencies:
        print(f"Average latency: {sum(latencies) / len(latencies):.1f}s")
    tokens = [r["total_tokens"] for r in scored if r.get("total_tokens")]
    if tokens:
        print(f"Average tokens per question: {sum(tokens) / len(tokens):.0f}")
    checks = [r["sql_consistent"] for r in scored if r.get("sql_consistent") is not None]
    if checks:
        print(f"SQL shown matches SQL executed: {sum(checks)}/{len(checks)}")
    if errors:
        print(f"Errors (not scored): {len(errors)} -> {[r['id'] for r in errors]}")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / f"run_{label}_{datetime.now():%Y%m%d_%H%M%S}.json"
    out_path.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved details to {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ids", nargs="*", help="run only these question ids, e.g. q01 q12")
    args = parser.parse_args()
    asyncio.run(main(args.ids))