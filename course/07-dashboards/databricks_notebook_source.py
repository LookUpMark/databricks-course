# Databricks notebook source
# Assignment 07 - AI/BI Dashboards.
# Data-prep half of the assignment: builds the curated view a dashboard needs.
# The dashboard itself is created in the workspace UI (see README).

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 07 — Dashboards
# MAGIC
# MAGIC **Goal**: learn that dashboards are datasets + widgets, and datasets should
# MAGIC be curated views with business logic baked in — not raw tables.
# MAGIC
# MAGIC ### Data flow and permission model
# MAGIC
# MAGIC The curated view defines shared business logic. Read-only SQL datasets select data from
# MAGIC that view; chart widgets visualize the dataset fields. A line chart is suitable for a
# MAGIC time trend, a bar chart for categories, and a counter for one aggregate.
# MAGIC
# MAGIC A dashboard filter changes what is displayed; it does not protect rows. Published
# MAGIC dashboards are snapshots of the draft and need to be republished after edits. With Share
# MAGIC data permissions, queries use the publisher's data access. With Individual data
# MAGIC permissions, viewers use their own Unity Catalog data access and row filters; compute
# MAGIC access still uses the publisher's credentials.
# MAGIC
# MAGIC Never use a dashboard filter as access control. Enforce row/column restrictions in Unity
# MAGIC Catalog and select the publish mode for the actual intended audience.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Define paid revenue once and build three dashboard datasets at explicit grains.
# MAGIC - Choose visualization fields, labels and data permissions deliberately.
# MAGIC - Verify the published experience and explain what changes in operational deployment.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Keep topic 03's `orders` table. Set `catalog` and `schema` to its existing writable scratch namespace. The notebook prepares `<catalog>.<schema>.v_orders_revenue`. Use a SQL warehouse you can access and permission to create and publish a dashboard.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Define dataset grains and check that totals agree
# MAGIC
# MAGIC The source and revenue view have one row per order. The view assigns the order amount to paid rows and zero to other statuses. Each dataset chooses its own aggregation over that shared rule. This makes the status chart include pending and refund categories with zero counted revenue and keeps the KPI consistent with the sum of daily values.
# MAGIC
# MAGIC | Dataset | Result grain | Expected shape |
# MAGIC |---|---|---|
# MAGIC | Daily revenue | One row per date represented in the source | Five dates. March 1 and May 11 contribute zero. Dates absent from the source remain absent. |
# MAGIC | Revenue by status | One row per status | Paid EUR 470, pending zero, refund zero. |
# MAGIC | Total revenue KPI | One row for the full input | EUR 470 before applying any dashboard filters. |
# MAGIC
# MAGIC Place the time field on the horizontal axis and revenue on the vertical axis of the line chart. Use status categories and their aggregate for the bar chart. Set the counter to `total_revenue`, with EUR in its label or formatting. Titles should distinguish a sum from an order count. Recheck all totals after adding a filter. A date control can only affect the widgets it is wired to, and dataset grain determines which fields are available to wire up.
# MAGIC
# MAGIC An operational widget needs its own question and data contract. For example, a count of pending orders by order date shows backlog activity in this synthetic dataset. Define pending counts explicitly and include a time window or last refreshed timestamp if readers must decide whether to act. A revenue chart alone cannot show order processing health.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Separate the viewer experience from the query identity
# MAGIC
# MAGIC When reviewing publication, answer three questions. Who can open the published dashboard? Which credentials are used for data? Which compute runs the datasets? The answer to the first is the dashboard sharing configuration. The data permission mode determines whether the publisher's or the individual viewer's access applies. The selected warehouse supplies the compute.
# MAGIC
# MAGIC Before publishing with publisher data permissions, review exactly which result sets would be available to the intended audience. With individual data permissions, confirm that a viewer who has the expected catalog access can render the dashboards and that a viewer with a narrower scope receives only their authorized results or the expected permission outcome. A visualization can hide a field from view, but that is a design choice. Enforce access on the governed objects.
# MAGIC
# MAGIC When a chart is blank, use the dataset editor to see whether the query returns rows. Check the configured warehouse, resolved view name, viewer data identity, filters and chart bindings in that order. Record if the saved draft runs but the published URL still has the preceding configuration. Republish after updating the draft.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Take a dashboard from a lab to a release
# MAGIC
# MAGIC Keep a record of the governed view definition, read queries, warehouse, audience and data permission mode. Confirm each dataset against the signed-off metric definition before publishing. A development dashboard can be moved through an exported definition or a bundle when the team needs reviewable deployment. Resolve environment-specific data and warehouse dependencies before publication.
# MAGIC
# MAGIC For production, decide whether data freshness comes from queries, scheduled refreshes or upstream jobs. Give viewers a freshness signal when decisions depend on recent data. Before replacing a published version, capture its existing configuration and check the new version against the same seed or validation cases. An owner should be able to explain how to restore a previously published configuration if a required chart or permission setting changes.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Run the view and verification cells for your topic 03 namespace. Confirm the KPI query returns EUR 470.
# MAGIC 2. In **New → Dashboard → Data**, add three SQL datasets using the read queries shown in the verification cell. Copy only each `SELECT` and substitute the actual catalog and schema for the notebook's interpolated name.
# MAGIC 3. Add a line chart with `order_date` and `daily_revenue`, a bar chart with `status` and `total`, and a counter with `total_revenue`. Verify values and EUR labeling.
# MAGIC 4. Choose **Publish** and select the intended data permission mode. Open the published URL and compare it with the edited draft and reference totals.
# MAGIC 5. Describe one operations widget with a specific metric, dataset grain and freshness requirement. Record the URL as `<dashboard-url>`.

# COMMAND ----------
import re

dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set catalog and schema widgets to your pre-created writable Unity Catalog schema.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("catalog and schema must be simple Unity Catalog identifiers (letters, digits, underscores).")

# COMMAND ----------
# DBTITLE 1,Exercise 1 — curated view with revenue semantics
# Business logic lives in the view so every dashboard dataset agrees on it.
scratch = f"`{catalog}`.`{schema}`"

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
# DBTITLE 1,Verify the datasets the dashboard will use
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
# MAGIC ## Exercise 2-5 — build the dashboard in the UI
# MAGIC
# MAGIC 1. In the sidebar, select **New → Dashboard**.
# MAGIC 2. Select **Data → Add SQL dataset** for each query against
# MAGIC    `{catalog}.{schema}.v_orders_revenue`.
# MAGIC 3. Widgets: line chart (daily_revenue), bar chart (by status), counter (KPI).
# MAGIC 4. Choose the publication mode in LESSON.md, publish, and share with the intended viewers. With **Individual data permissions**, data access uses each viewer's permissions. Compute access uses the publisher's credentials.
# MAGIC

# COMMAND ----------
# MAGIC %md
# MAGIC ### SQL to paste in the dashboard datasets
# MAGIC
# MAGIC Replace the catalog and schema placeholders in each block using your notebook widget values.
# MAGIC Create one SQL dataset per block. Run each dataset before attaching a visualization.
# MAGIC
# MAGIC **Daily revenue**
# MAGIC
# MAGIC ~~~sql
# MAGIC SELECT order_date, SUM(revenue) AS daily_revenue
# MAGIC FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
# MAGIC GROUP BY order_date
# MAGIC ORDER BY order_date
# MAGIC ~~~
# MAGIC
# MAGIC **Revenue by status**
# MAGIC
# MAGIC ~~~sql
# MAGIC SELECT status, SUM(revenue) AS total
# MAGIC FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
# MAGIC GROUP BY status
# MAGIC ORDER BY total DESC
# MAGIC ~~~
# MAGIC
# MAGIC **Total revenue KPI**
# MAGIC
# MAGIC ~~~sql
# MAGIC SELECT SUM(revenue) AS total_revenue
# MAGIC FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
# MAGIC ~~~

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Confirm the published KPI equals the sum of the daily and status datasets for the unfiltered seed data. Explain the dashboard audience and data permission mode, and how you would verify the view using a viewer with the intended scope.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Replace this cell with: `<dashboard-url>`, audience category, and one paragraph on which
# MAGIC widget you'd add for "ops health" and why.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Unpublish or delete your assignment dashboard after saving evidence if you no longer need it. Keep the topic 03 `orders` table through topic 13. Drop your `v_orders_revenue` view only when its consumers are finished.
