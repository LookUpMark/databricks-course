# Databricks notebook source
# Assignment 07 — AI/BI Dashboards.
# Data-prep half of the assignment: builds the curated view a dashboard needs.
# The dashboard itself is created in the workspace UI (see README).

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 07 — worked solution
# MAGIC
# MAGIC The notebook part of the assignment with the output to expect from each cell, then an example deliverable for the dashboard you build in the UI.

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: none from the two widget cells below. An empty widget, or a value that is not a simple identifier (letters, digits, underscores), raises `ValueError`.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
import re

# Both widgets start empty: `catalog` and `schema` name the topic 03 namespace that holds `orders`.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------
# DBTITLE 1,Read and validate the widget values
# The two widget values name the namespace used by the view and by every dashboard dataset query.
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
# Both checks stop the notebook before the view cell writes anything.
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set catalog and schema widgets to your pre-created writable Unity Catalog schema.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("catalog and schema must be simple Unity Catalog identifiers (letters, digits, underscores).")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: `View created.`

# COMMAND ----------
# DBTITLE 1,Exercise 1 — curated view with revenue semantics
# Business logic lives in the view so every dashboard dataset agrees on it.
# `scratch` is the backticked `<catalog>`.`<schema>` prefix shared by the view and by the `orders` table it reads.
scratch = f"`{catalog}`.`{schema}`"

# Creates or replaces the view with one row per order: `revenue` is the amount of a paid order and zero otherwise.
spark.sql(f"""
CREATE OR REPLACE VIEW {scratch}.v_orders_revenue AS
SELECT
  order_id,
  order_date,
  CASE WHEN status = 'paid' THEN amount ELSE 0 END AS revenue,
  status
FROM {scratch}.orders
""")
print("View created.")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: three tables. On the seed data: five rows by `order_date`, with March 1 and May 11 at 0; one row per status, `paid` at 470 and the other two at 0; a single `total_revenue` of 470.

# COMMAND ----------
# DBTITLE 1,Verify the datasets the dashboard will use
# The three dashboard aggregations, run here first to check that the view returns data.
# Dataset 1: daily revenue trend
spark.sql(f"""
SELECT order_date, sum(revenue) AS daily_revenue
FROM {scratch}.v_orders_revenue GROUP BY order_date ORDER BY order_date
""").show()

# Dataset 2: revenue by status
spark.sql(f"""
SELECT status, sum(revenue) AS total FROM {scratch}.v_orders_revenue
GROUP BY status ORDER BY total DESC
""").show()

# Dataset 3: KPI
spark.sql(f"SELECT sum(revenue) AS total_revenue FROM {scratch}.v_orders_revenue").show()

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative only: take the values from your own dashboard.
# MAGIC
# MAGIC - Dashboard URL: `<dashboard-url>`, a placeholder and not a live dashboard; the real URL stays in the workspace.
# MAGIC - Intended audience category: the project team members who are allowed to read order revenue, described by role and never by name.
# MAGIC - Data permission mode: **Individual data permissions**, so that each viewer sees only what their own Unity Catalog permissions allow.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example answer to the written steps
# MAGIC
# MAGIC - Totals (Step 10): with no filter, the counter and the sum of each other dataset all read 470.
# MAGIC - Access check (Step 10): open the published URL as a viewer with that role; the three widgets render, and a viewer with a narrower scope gets only authorized results or the expected permission error.
# MAGIC - Operations-health widget (Step 11): a count of pending orders by order date, with a threshold color and its last refreshed time, because it surfaces a growing backlog before daily revenue changes.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Remove or unpublish only the dashboard you created for this assignment. Drop `v_orders_revenue` once no other assignment reads it, and only if the view is yours.
