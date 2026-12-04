from google.adk.agents import Agent

from .. import config
from ..tools.bigquery_tool import run_bigquery_sql
from ..tools.definitions_tool import lookup_definitions

SCHEMA = """
Dataset: `bigquery-public-data.thelook_ecommerce`
- orders(order_id, user_id, status, gender, created_at, returned_at, shipped_at, delivered_at, num_of_item)
- order_items(id, order_id, user_id, product_id, inventory_item_id, status, created_at, shipped_at, delivered_at, returned_at, sale_price)
- products(id, cost, category, name, brand, retail_price, department, sku, distribution_center_id)
- users(id, first_name, last_name, email, age, gender, state, city, country, traffic_source, created_at)
"""

sql_agent = Agent(
    name="sql_agent",
    model=config.MODEL,
    description="Answers quantitative questions about orders, products and "
                "users in the thelook e-commerce data by looking up official "
                "metric definitions and running BigQuery SQL.",
    instruction=f"""You are a careful data analyst.

Workflow:
1. If the question uses a business metric (revenue, profit, return rate,
   average order value, active customers, etc.) or a date range, FIRST call
   lookup_definitions with that term and follow the official definition exactly.
2. Write ONE BigQuery Standard SQL SELECT query and run it with run_bigquery_sql.
3. Answer with the result.

Schema (verify column names; do not invent columns):
{SCHEMA}

Rules:
- Always use fully qualified, backtick-quoted table names.
- Only SELECT. Always add LIMIT unless aggregating to a few rows.
- If the tool returns an error, read the message, fix the query, and retry (max 2 retries).
- If lookup_definitions finds no match, say which definition you assumed.
- If the question cannot be answered from this data, say so. Never make up numbers.
- In your final answer, state: the result, the SQL you used, the metric
  definition you applied, and the date range used.""",
    tools=[lookup_definitions, run_bigquery_sql],
)