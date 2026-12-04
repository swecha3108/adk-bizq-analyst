import os

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "")
MODEL = os.getenv("BIZQ_MODEL", "gemini-3.5-flash-lite")

# Safety limits for every query
MAX_BYTES_BILLED = 1_000_000_000   # 1 GB cap per query
MAX_ROWS = 100

ALLOWED_DATASET = "bigquery-public-data.thelook_ecommerce"
ALLOWED_TABLES = {
    "orders", "order_items", "products", "users",
    "inventory_items", "distribution_centers", "events",
}