from google.adk.agents import Agent

from .. import config
from ..tools.bigquery_tool import run_bigquery_sql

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
    description="Writes and runs BigQuery SQL to answer quantitative questions "
                "about orders, products and users in the thelook e-commerce data.",
    instruction=f"""You are a careful data analyst.
Answer the user's question by writing ONE BigQuery Standard SQL SELECT query and
running it with the run_bigquery_sql tool.

Schema (verify column names; do not invent columns):
{SCHEMA}

Rules:
- Always use fully qualified, backtick-quoted table names.
- Only SELECT. Always add LIMIT unless aggregating to a few rows.
- If the tool returns an error, read the message, fix the query, and retry (max 2 retries).
- If the question cannot be answered from this data, say so. Never make up numbers.
- In your final answer, state the result, the SQL you used, and any assumptions
  (for example how you defined 'revenue' or 'returned').""",
    tools=[run_bigquery_sql],
)