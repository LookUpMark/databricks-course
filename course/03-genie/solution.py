# Databricks notebook source
# Worked solution for Assignment 03. All rows are synthetic examples.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 03 — worked solution
# MAGIC
# MAGIC Fill the `catalog` and `schema` widgets and run the cells: they create the synthetic `orders` table and print the reference result. The agent is configured in the workspace UI; an example deliverable closes the notebook.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
import re

# Creates two text widgets with an empty default: the catalog and the personal scratch schema.
dbutils.widgets.text("catalog", "")
dbutils.widgets.text("schema", "")
# COMMAND ----------
# DBTITLE 1,Validate the widgets and build the schema name
# Reads and trims both widget values on every run.
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
# Stops before anything is written when a widget is empty or is not a simple SQL identifier.
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set both catalog and personal scratch schema widgets before writing.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("Catalog and schema must be simple SQL identifiers.")
# The quoted schema prefix that every table name below starts with.
fq_schema = f"`{catalog}`.`{schema}`"

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: the `DESCRIBE TABLE` result of `orders`, with the comment on the table and on each column.

# COMMAND ----------
# DBTITLE 1,Create the synthetic orders table
# The fully qualified name of the assignment's only table.
orders = f"{fq_schema}.`orders`"
# Replaces any table of that name with five synthetic orders: three paid, one refund and one pending.
# Run this cell only in your personal scratch schema.
spark.sql(f"""
CREATE OR REPLACE TABLE {orders} AS
SELECT * FROM VALUES
  (1, 100.0, 'paid', DATE'2026-01-10'),
  (2, 250.0, 'paid', DATE'2026-02-15'),
  (3, 80.0, 'refund', DATE'2026-03-01'),
  (4, 120.0, 'paid', DATE'2026-04-20'),
  (5, 300.0, 'pending', DATE'2026-05-11')
AS t(order_id, amount, status, order_date)
""")
# Adds the comments that give the table and each column their business meaning.
spark.sql(f"COMMENT ON TABLE {orders} IS 'SYNTHETIC e-commerce orders. Revenue is sum(amount) where status is paid.'")
spark.sql(f"ALTER TABLE {orders} ALTER COLUMN order_id COMMENT 'Synthetic order identifier.'")
spark.sql(f"ALTER TABLE {orders} ALTER COLUMN amount COMMENT 'Synthetic order amount in EUR.'")
spark.sql(
    f"ALTER TABLE {orders} ALTER COLUMN status COMMENT 'Synthetic status: paid, pending, or refund. Only paid counts as revenue.'"
)
spark.sql(f"ALTER TABLE {orders} ALTER COLUMN order_date COMMENT 'Synthetic order date.'")
# Prints the table with its comments; `truncate=False` keeps long lines whole.
spark.sql(f"DESCRIBE TABLE {orders}").show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: three rows, `2026-01` with `revenue_eur` 100, `2026-02` with 250 and `2026-04` with 120. No row for the March refund or the May pending order.

# COMMAND ----------
# DBTITLE 1,Expected answer for monthly paid revenue
# The reference result for the agent: paid revenue per month of order date, in chronological order.
spark.sql(f"""
SELECT date_format(order_date, 'yyyy-MM') AS month, sum(amount) AS revenue_eur
FROM {orders}
WHERE status = 'paid'
GROUP BY date_format(order_date, 'yyyy-MM')
ORDER BY month
""").show()

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Synthetic example: use your own run values.
# MAGIC
# MAGIC - Agent name: `<genie-agent>`
# MAGIC - Configured: two instructions, one the revenue definition (only paid orders count, amounts in EUR), plus the monthly paid-revenue SQL example.
# MAGIC - Questions: total paid revenue, paid revenue by month, pending orders.
# MAGIC - Answers: EUR 470 total; 100/250/120 for Jan, Feb and Apr 2026; 1 pending order.
# MAGIC - SQL correct: for revenue answers, only when the SQL filters to `status = 'paid'`.
# MAGIC - Added after review: the first monthly answer counted every order, so the revenue definition gained "only paid orders".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Nothing to delete while later topics still need the agent (topic 04) and `orders` (topics 05, 07 and 13). Afterwards, uncomment the last cell to drop the table, only if you are allowed to.

# COMMAND ----------
# DBTITLE 1,Drop the orders table once later topics are done
# spark.sql(f"DROP TABLE IF EXISTS {orders}")
