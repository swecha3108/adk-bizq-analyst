# Data Dictionary: thelook_ecommerce

Dataset: `bigquery-public-data.thelook_ecommerce`

These are the metric definitions used by this project. They are project
decisions, written down so every answer uses the same rules.

## Tables

- **orders**: one row per order. Columns: order_id, user_id, status, gender,
  created_at, returned_at, shipped_at, delivered_at, num_of_item.
- **order_items**: one row per item in an order. Columns: id, order_id,
  user_id, product_id, inventory_item_id, status, created_at, shipped_at,
  delivered_at, returned_at, sale_price.
- **products**: one row per product. Columns: id, cost, category, name, brand,
  retail_price, department, sku, distribution_center_id.
- **users**: one row per customer. Columns: id, first_name, last_name, email,
  age, gender, state, city, country, traffic_source, created_at.

## Order status values

Cancelled, Complete, Processing, Returned, Shipped.

## Metric definitions

### Revenue
Sum of `order_items.sale_price` for items whose `status` is NOT 'Cancelled'
and NOT 'Returned'. Use `order_items.created_at` for the date.

### Gross sales
Sum of `order_items.sale_price` for all items, regardless of status.

### Returned orders
Orders in the `orders` table where `status = 'Returned'`.

### Return rate
Number of orders with status 'Returned' divided by the number of orders with
status NOT 'Cancelled'. Show it as a percentage.

### Average order value (AOV)
Revenue divided by the number of distinct `order_id` values that count toward
revenue.

### Profit
For each item, `order_items.sale_price - products.cost` (join on
`order_items.product_id = products.id`), summed over items that count toward
revenue.

### Profit margin
Profit divided by revenue, shown as a percentage.

### Active customer
A user with at least one order whose status is NOT 'Cancelled' in the period
being asked about.

### New customer
A user whose `users.created_at` falls inside the period being asked about.

### Top products or categories
Rank by revenue (as defined above) unless the question says otherwise.

## Time rules

- Order date means `created_at` on the table being used.
- Quarters and months are calendar quarters and months.
- If the user says "last month" or "last quarter", compute it from
  CURRENT_DATE() and state the exact date range used in the answer.
- Always list the date range and the metric definition in the assumptions.