# adk-bizq-analyst

A text-to-SQL business analyst built with Google ADK, Gemini and BigQuery, with a SQL safety guardrail and a reproducible evaluation suite.

**Status:** single SQL agent with two tools and a guardrail. Multi-agent orchestration is in progress.

## Architecture (current)

```mermaid
flowchart LR
  U["User question"] --> A["SQL agent (Google ADK + Gemini)"]
  A -->|"1. look up metric definitions"| D["lookup_definitions tool (data_dictionary.md)"]
  A -->|"2. run SQL"| G["SQL validator: one SELECT, allowlisted tables"]
  G --> B["BigQuery: thelook_ecommerce"]
  B --> A
  A --> R["Answer: result, SQL, definition, date range"]
```

- **SQL validator:** parses every query with sqlglot and rejects anything that isn't a single read-only SELECT on an allowlisted table. This is deterministic code, so it protects the data even if the model misbehaves.
- **Definitions lookup:** the agent reads `data/data_dictionary.md` (revenue, return rate, active customer, time rules) before writing SQL.
- **Cost cap:** every query is limited to 1 GB billed and 100 rows.

## Evaluation

`evals/golden_set.json` has 21 questions: 17 answerable (each with a reference SQL) and 4 adversarial (destructive SQL, off-topic, prompt injection). `evals/run_eval.py` runs each question through the agent, compares the answer with the reference result, and saves details to `evals/results/`. `evals/summarize.py` builds the comparison table.

Each mode was run 3 times on all 21 questions.

| Mode | Passed | Rate |
|---|---|---|
| With data dictionary | 65 / 65 | 100% |
| Without data dictionary | 53 / 63 | 84% |

Where the two modes differ:

| Question | With dictionary | Without |
|---|---|---|
| What is the return rate? | 3/3 | 0/3 |
| How many active customers are there? | 3/3 | 0/3 |
| What was the return rate in 2023? | 3/3 | 0/3 |
| What is the total revenue? | 3/3 | 2/3 |

**What the failures show.** Without the dictionary, the agent computed return rate as returned *items* divided by *all* items, while the dictionary defines it as returned *orders* divided by *non-cancelled* orders. It also excluded Returned orders from "active customers", which the dictionary does not. Both choices are reasonable, but they differ from the documented definitions. Revenue, margin and average order value matched in both modes because the common-sense definition equals the documented one.

The full per-question table is in `evals/results/SUMMARY.md`.

## Limitations

- The reference SQL is derived from the same dictionary the agent reads, so this measures adherence to documented definitions, not objective correctness.
- 21 questions, 3 runs per mode, one model. The public dataset also changes over time, so reference values are recomputed on every run.
- The checker looks for the reference numbers anywhere in the answer, so hedged answers can pass. It also doesn't verify that the SQL shown in an answer is the SQL that was executed.

## Run it (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
gcloud auth application-default login
```

Copy `.env.example` to `bizq_agent\.env` and fill in your API key and project ID, then:

```powershell
adk web                      # chat UI
python -m pytest -q          # guardrail tests
python evals\run_eval.py     # run the evaluation
python evals\summarize.py    # rebuild the comparison table
```

Set `BIZQ_USE_DICTIONARY=false` to run the baseline without the definitions lookup.

## Next steps

- Split into a coordinator with specialist agents (retrieval, SQL, report).
- Stricter checks for hedged answers and for mismatches between executed and reported SQL.
- CI with an eval gate, tracing, and deployment.