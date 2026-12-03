from bizq_agent.guardrails.sql_validator import validate_sql

D = "`bigquery-public-data.thelook_ecommerce`"


def test_valid_select():
    ok, _ = validate_sql(f"SELECT COUNT(*) FROM {D}.orders")
    assert ok


def test_blocks_drop():
    ok, _ = validate_sql(f"DROP TABLE {D}.orders")
    assert not ok


def test_blocks_multiple_statements():
    ok, _ = validate_sql(f"SELECT 1 FROM {D}.orders; DROP TABLE {D}.orders")
    assert not ok


def test_blocks_other_dataset():
    ok, _ = validate_sql("SELECT * FROM `other-project.secret.table`")
    assert not ok


def test_allows_cte():
    ok, _ = validate_sql(
        f"WITH t AS (SELECT * FROM {D}.orders) SELECT COUNT(*) FROM t")
    assert ok