# Databricks notebook source
# Assignment 07 — AI/BI Dashboards.
# Data-prep half of the assignment: builds the curated view a dashboard needs.
# The dashboard itself is created in the workspace UI (see README).

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 07 — AI/BI Dashboards
# MAGIC
# MAGIC Create one revenue view from the topic 03 `orders` table, then build, publish and share a dashboard with three widgets in the workspace UI, and collect the evidence listed under Deliverable.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Required: the catalog and schema of the topic 03 `orders` table in the widgets, a SQL warehouse you can use, and permission to create a view in that schema and to create and publish a dashboard.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Set the catalog and schema widgets
# MAGIC
# MAGIC 1. Run **Create the catalog and schema widgets**, then set both widgets to the topic 03 catalog and to the personal schema that holds the `orders` table.
# MAGIC 2. Run **Read and validate the widget values**. No output means both values were accepted; a `ValueError` points at an empty widget or at a value that is not a simple identifier.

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
# MAGIC ## Step 2 — Create the revenue view
# MAGIC
# MAGIC 1. Run **Exercise 1 — curated view with revenue semantics**: it prints `View created.` and creates `<catalog>.<schema>.v_orders_revenue`, where `revenue` is the amount of a `paid` order and `0` for any other status.
# MAGIC 2. Run it once, in this notebook, before the dashboard exists.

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
# MAGIC ## Step 3 — Check what the three datasets return
# MAGIC
# MAGIC 1. Run **Verify the datasets the dashboard will use**: it shows three result tables over the new view, one per future dashboard dataset.
# MAGIC 2. On the seed data, expect five rows by `order_date` with March 1 and May 11 at 0, then one row per status with `paid` at 470 and the other two at 0, then a single `total_revenue` of 470.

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
# MAGIC ## Step 4 — Create the dashboard
# MAGIC
# MAGIC 1. Choose **New → Dashboard** in the sidebar, then name the new dashboard for this assignment.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Add the three SQL datasets
# MAGIC
# MAGIC Under **Data**, select **Add SQL dataset** once per query below, paste it, name it as its bold label, and run it in the dataset editor on a SQL warehouse you can use.
# MAGIC
# MAGIC 1. Replace `YOUR_CATALOG` and `YOUR_SCHEMA` with the widget values of Step 1. Keep the backticks.
# MAGIC 2. A placeholder left unchanged makes the query fail. Add only these `SELECT` queries, never the `CREATE VIEW`.
# MAGIC 3. Each query must return rows that match Step 3.
# MAGIC
# MAGIC **Daily revenue**
# MAGIC
# MAGIC ```sql
# MAGIC SELECT order_date, SUM(revenue) AS daily_revenue
# MAGIC FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
# MAGIC GROUP BY order_date
# MAGIC ORDER BY order_date
# MAGIC ```
# MAGIC
# MAGIC **Revenue by status**
# MAGIC
# MAGIC ```sql
# MAGIC SELECT status, SUM(revenue) AS total
# MAGIC FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
# MAGIC GROUP BY status
# MAGIC ORDER BY total DESC
# MAGIC ```
# MAGIC
# MAGIC **Total revenue KPI**
# MAGIC
# MAGIC ```sql
# MAGIC SELECT SUM(revenue) AS total_revenue
# MAGIC FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
# MAGIC ```

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Add a line chart, a bar chart and a counter
# MAGIC
# MAGIC Bind each new widget to one dataset, and use only the fields that dataset returns:
# MAGIC
# MAGIC 1. Line chart on **Daily revenue**: horizontal axis `order_date`, vertical axis `daily_revenue`.
# MAGIC 2. Bar chart on **Revenue by status**: one bar per `status`, sized by `total`.
# MAGIC 3. Counter on **Total revenue KPI**: the number is `total_revenue`; make its label or number format say EUR.
# MAGIC
# MAGIC A chart that stays blank: LESSON.md, section "Separate the viewer experience from the query identity".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 7 — Arrange, title and save the dashboard
# MAGIC
# MAGIC 1. Drag the three widgets into a layout that can be read with the queries closed.
# MAGIC 2. Title every widget, and make each title say that the value is a sum of revenue, not a count of orders.
# MAGIC 3. A filter only narrows what is on screen, and viewers can change it. If you add one, recheck the three totals, and never use a filter or a hidden chart in place of Unity Catalog row and column rules.
# MAGIC 4. Save the dashboard.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 8 — Publish and choose the data permission mode
# MAGIC
# MAGIC 1. Select **Publish**.
# MAGIC 2. Pick the mode for your audience:
# MAGIC    - **Share data permissions**: queries use your data and compute permissions, so viewers see results they could not query themselves. Choose it only when the audience should see exactly what you see.
# MAGIC    - **Individual data permissions**: each viewer's own permissions decide the data returned; the warehouse runs with your credentials. Each viewer also needs read access to the dashboard and to whatever its datasets query in Unity Catalog.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 9 — Open the published dashboard and share it
# MAGIC
# MAGIC 1. Copy the published URL and open it. All three widgets must render data from the view.
# MAGIC 2. Share the dashboard with its intended users or group.
# MAGIC 3. The real URL and the access list stay in the workspace; in your notes the URL is `<dashboard-url>` and no user or group is named.
# MAGIC
# MAGIC Published page unlike the saved draft? Note it and publish again; the causes are in LESSON.md, section "Separate the viewer experience from the query identity".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 10 — Verify the published dashboard
# MAGIC
# MAGIC Write two notes:
# MAGIC
# MAGIC 1. Totals: with no filter applied, does the counter equal the sum of the daily values and of the status values? On the seed data both sums are EUR 470.
# MAGIC 2. Access: the audience category you shared with, the mode you picked, and how you would test the view as a viewer with that scope.
# MAGIC
# MAGIC **Your answer:**

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 11 — Propose a widget for operations health
# MAGIC
# MAGIC Describe one more widget that would show whether orders are being processed well:
# MAGIC
# MAGIC 1. Its metric and the grain of its dataset, for example a count of pending orders by order date.
# MAGIC 2. A time window or a last refreshed time, if readers must decide whether to act.
# MAGIC 3. Why the three revenue widgets cannot show that.
# MAGIC
# MAGIC **Your answer:**
# MAGIC
# MAGIC What an operational widget needs: LESSON.md, section "Define dataset grains and check that totals agree".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a Markdown cell below this one and record:
# MAGIC
# MAGIC - The dashboard URL, written as `<dashboard-url>`.
# MAGIC - The intended audience category and the data permission mode.
# MAGIC - Your totals check and access note from Step 10.
# MAGIC - One paragraph on the widget you would add for operations health, and why it helps.
# MAGIC - This notebook as executed: leave the output of the cells in Steps 2 and 3 visible.
# MAGIC
# MAGIC Leave user and group names out of your notes; the real URL and the access list stay in the workspace.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Once the evidence is recorded, unpublish or delete the dashboard you created for this assignment. Drop `v_orders_revenue` once nothing else reads it and only if the view is yours, and keep the topic 03 `orders` table through topic 13.
