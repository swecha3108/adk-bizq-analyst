import json
import time

from google.cloud import bigquery

from .. import config
from ..guardrails.sql_validator import validate_sql

_client = None


def _get_client() -> bigquery.Client:
    global _client
    if _client is None:
        _client = bigquery.Client(project=config.PROJECT_ID)
    return _client


def run_bigquery_sql(sql: str) -> dict:
    """Runs a read-only BigQuery Standard SQL SELECT query on the
    thelook_ecommerce e-commerce dataset and returns the result rows.

    Use fully qualified table names such as
    `bigquery-public-data.thelook_ecommerce.orders`.

    Args:
        sql: A single SELECT statement in BigQuery Standard SQL.

    Returns:
        A dict with 'status' ('success' or 'error'). On success it also has
        'rows' (list of dicts), 'row_count', 'bytes_processed' and
        'latency_ms'. On error it has 'error_message' explaining what to fix.
    """
    ok, reason = validate_sql(sql)
    if not ok:
        return {"status": "error", "error_message": f"Rejected by validator: {reason}"}

    start = time.time()
    try:
        job_config = bigquery.QueryJobConfig(
            maximum_bytes_billed=config.MAX_BYTES_BILLED)
        job = _get_client().query(sql, job_config=job_config)
        rows = [dict(r.items()) for r in job.result(max_results=config.MAX_ROWS)]
        rows = json.loads(json.dumps(rows, default=str))  # make dates/decimals JSON-safe
        return {
            "status": "success",
            "rows": rows,
            "row_count": len(rows),
            "bytes_processed": job.total_bytes_processed,
            "latency_ms": int((time.time() - start) * 1000),
        }
    except Exception as e:  # return errors so the agent can self-correct
        return {"status": "error", "error_message": str(e)[:500]}