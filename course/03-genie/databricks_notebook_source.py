# Databricks notebook source
# Assignment 03 — Genie. All rows are synthetic.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 03 — Genie
# MAGIC
# MAGIC Enter your assigned catalog and personal scratch schema. Genie Agent setup
# MAGIC is a UI exercise; the notebook creates the synthetic data source only.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Configure Genie over the topic's synthetic table and express paid revenue as a testable business rule.
# MAGIC - Choose useful sources, descriptions, instructions and examples.
# MAGIC - Validate generated SQL against independently calculated answers.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Use your scratch catalog and schema, an approved SQL warehouse and access to Genie Agents. Run the setup and revenue reference cells before working in the UI. The notebook creates `<catalog>.<schema>.orders`.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Define the metric before asking the question
# MAGIC
# MAGIC The synthetic table has one row per order. `order_id` identifies it, `order_date` determines its month, `amount` is denominated in EUR, and `status` distinguishes paid, pending and refund rows. Paid revenue sums `amount` only for `status = 'paid'`. Monthly paid revenue groups those rows by month of order date and sorts the result chronologically.
# MAGIC
# MAGIC Attach the meaning of individual columns to table metadata. Put rules that apply across questions in the agent instructions and show the intended query shape under **Examples**. These sources complement one another. The example uses an ordinary read-only query, while trusted assets are curated parameterized examples or functions where supported. Inspect the generated SQL whichever evidence the agent used.
# MAGIC
# MAGIC A grouped query only emits months with qualifying rows. The seed data produces January, February and April 2026. If a business user wants every month including months with zero paid revenue, that is another query contract and requires a month calendar or equivalent series and an explicit fill rule. Compare answers against the contract you chose.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Build and reuse a small reference set
# MAGIC
# MAGIC Check the source, predicate, grain and calculation before judging the answer prose. Different queries can reach the same aggregate by accident. The three exercise cases use different combinations of grouping and filters.
# MAGIC
# MAGIC | Prompt | Expected result for the seed data | Query evidence |
# MAGIC |---|---|---|
# MAGIC | Total paid revenue | EUR 470 | Sum over paid rows without monthly grouping. |
# MAGIC | Paid revenue by month | January EUR 100, February EUR 250, April EUR 120 | Paid predicate plus order month as the grouping key. |
# MAGIC | Count pending orders | One | Pending predicate and an order count. |
# MAGIC | Revenue by country | No country dimension in the source | An explicit limitation or a clarifying question. |
# MAGIC
# MAGIC Use the last case as an extension to see how Genie handles a question beyond its data. Record a weak answer and identify whether the issue is the source, the vocabulary, the query, or the presentation. Change one instruction or example, ask the original question again, and rerun a neighboring question such as the pending count. Keeping the input and reference result fixed lets you attribute observed differences more carefully.
# MAGIC
# MAGIC Check access independently of quality. The warehouse executes SQL. Unity Catalog evaluates the querying identity and can apply row filters and column masks. If users have different data scope, agree on the business rule and validate an expected result for each appropriate viewer scope.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Prepare the agent for another consumer
# MAGIC
# MAGIC Topic 04 calls the Genie Agent from code. Keep the agent ID in your workspace and capture the reference question that demonstrates its expected behavior. The caller should review the answer and SQL attachments if they are available. An application can surface the evidence with the answer so the same semantics check remains possible outside the UI.
# MAGIC
# MAGIC To recreate this configuration in another workspace, resolve the equivalent catalog, schema, table and warehouse. Update the example's fully qualified table name and confirm that local statuses and units still match the instructions. Repeat the reference set after editing business definitions, switching the source, or changing the execution context. For a shared agent keep an accountable owner of the revenue definition and example queries.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Fill `catalog` and `schema`, run the table creation and check the reference query. The only source for this exercise is `<catalog>.<schema>.orders`.
# MAGIC 2. In **Genie Agents → New**, select that table and create the agent. Review context suggestions and verify the configured warehouse.
# MAGIC 3. In **Configure**, define paid revenue and month grouping. Under **Examples**, add the reference `SELECT` with your actual catalog and schema.
# MAGIC 4. Ask the three reference questions and inspect each SQL result. Compare the filters, grouping and totals with the table above.
# MAGIC 5. Refine one instruction and repeat a question. Keep the agent ID in your workspace for Assignment 04.

# COMMAND ----------
# MAGIC %md
# MAGIC ## The context and answer mode both matter
# MAGIC
# MAGIC A Genie Agent uses the selected Unity Catalog assets, metadata, instructions, example SQL,
# MAGIC and trusted assets where available. These are different kinds of context: an example query
# MAGIC shows a query pattern; a trusted asset is a curated reusable query or function. A comment on
# MAGIC a scratch table is helpful, but does not certify the table or prove how an answer was produced.
# MAGIC
# MAGIC For this exercise's structured revenue question, use Chat mode when available: it is intended
# MAGIC for a question answerable with one SQL query. Standard Agent mode supports more complex,
# MAGIC multi-step investigation; Flash is optimized for faster simple questions. Inspect the SQL and
# MAGIC compare the result with the notebook reference instead of relying on the mode label.
# MAGIC
# MAGIC The configured warehouse provides compute. Data access is still evaluated for each user
# MAGIC through Unity Catalog, including row filters and column masks on the source tables.

# COMMAND ----------
import re

dbutils.widgets.text("catalog", "")
dbutils.widgets.text("schema", "")
# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set both catalog and personal scratch schema widgets before writing.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("Catalog and schema must be simple SQL identifiers.")
fq_schema = f"`{catalog}`.`{schema}`"

# COMMAND ----------
orders = f"{fq_schema}.`orders`"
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
spark.sql(f"COMMENT ON TABLE {orders} IS 'SYNTHETIC e-commerce orders. Revenue is sum(amount) where status is paid.'")
spark.sql(f"ALTER TABLE {orders} ALTER COLUMN order_id COMMENT 'Synthetic order identifier.'")
spark.sql(f"ALTER TABLE {orders} ALTER COLUMN amount COMMENT 'Synthetic order amount in EUR.'")
spark.sql(
    f"ALTER TABLE {orders} ALTER COLUMN status COMMENT 'Synthetic status: paid, pending, or refund. Only paid counts as revenue.'"
)
spark.sql(f"ALTER TABLE {orders} ALTER COLUMN order_date COMMENT 'Synthetic order date.'")
spark.sql(f"DESCRIBE TABLE {orders}").show(truncate=False)

# COMMAND ----------
# DBTITLE 1,Expected answer for monthly paid revenue
spark.sql(f"""
SELECT date_format(order_date, 'yyyy-MM') AS month, sum(amount) AS revenue_eur
FROM {orders}
WHERE status = 'paid'
GROUP BY date_format(order_date, 'yyyy-MM')
ORDER BY month
""").show()

# COMMAND ----------
# MAGIC %md
# MAGIC ### SQL example for the Genie Agent
# MAGIC
# MAGIC In **Configure → Examples**, use this query after replacing `YOUR_CATALOG` and `YOUR_SCHEMA`
# MAGIC with the two widget values. Keep the identifier quotes.
# MAGIC
# MAGIC ~~~sql
# MAGIC SELECT date_format(order_date, 'yyyy-MM') AS month, SUM(amount) AS revenue_eur
# MAGIC FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.orders
# MAGIC WHERE status = 'paid'
# MAGIC GROUP BY date_format(order_date, 'yyyy-MM')
# MAGIC ORDER BY month
# MAGIC ~~~

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Confirm that the monthly SQL excludes refund and pending orders and that the pending query still returns one. Record the change you made to context, the response you compared, and any access limitation.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Follow LESSON.md to create a Genie Agent, add two instructions and an example SQL query,
# MAGIC and review the SQL behind three questions. Record `<genie-agent>`, the questions,
# MAGIC SQL review, and one instruction you refined. Keep the agent through topic 04
# MAGIC and the table through topics 05, 07 and 13.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC After saving evidence, drop only the assignment table if authorized:

# COMMAND ----------
# spark.sql(f"DROP TABLE IF EXISTS {orders}")
