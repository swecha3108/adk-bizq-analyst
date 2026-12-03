import sqlglot
from sqlglot import exp

from .. import config

FORBIDDEN = (exp.Insert, exp.Update, exp.Delete, exp.Drop,
             exp.Create, exp.Alter, exp.Merge)


def validate_sql(sql: str) -> tuple[bool, str]:
    """Return (is_valid, reason). Allows exactly one read-only SELECT
    that touches only allowlisted tables."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="bigquery") if s]
    except sqlglot.errors.ParseError as e:
        return False, f"SQL parse error: {e}"

    if len(statements) != 1:
        return False, "Exactly one SQL statement is allowed."

    stmt = statements[0]
    if not isinstance(stmt, (exp.Select, exp.Union)):
        return False, "Only SELECT queries are allowed."
    if any(stmt.find(node) for node in FORBIDDEN):
        return False, "Data-modifying statements are not allowed."

    cte_names = {cte.alias for cte in stmt.find_all(exp.CTE)}
    for table in stmt.find_all(exp.Table):
        if table.name in cte_names and not table.db:
            continue  # reference to a CTE, not a real table
        full_dataset = ".".join(p for p in (table.catalog, table.db) if p)
        if full_dataset != config.ALLOWED_DATASET:
            return False, (f"Table '{table.sql()}' not allowed. Use fully "
                           f"qualified tables from {config.ALLOWED_DATASET}.")
        if table.name not in config.ALLOWED_TABLES:
            return False, f"Table '{table.name}' is not in the allowlist."

    return True, "ok"