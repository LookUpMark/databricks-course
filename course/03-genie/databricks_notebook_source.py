# Databricks notebook source
# Assignment 03 — Genie Agents. All rows are synthetic.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 03 — Genie Agents
# MAGIC
# MAGIC Create the synthetic `orders` table from this notebook, then configure a Genie Agent on it in the workspace UI and review the SQL behind three questions.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Required: a personal scratch schema you can create tables in, and access to Genie Agents and to a SQL warehouse you can use.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Set the catalog and schema widgets
# MAGIC
# MAGIC 1. Run **Create the catalog and schema widgets**, then type your catalog into `catalog` and your personal scratch schema into `schema`.
# MAGIC 2. Run **Validate the widgets and build the schema name**: it stops with a `ValueError` when a widget is empty or is not a simple SQL identifier.
# MAGIC
# MAGIC The table of the next step is written into `<catalog>.<schema>`.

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
# MAGIC ## Step 2 — Create the synthetic `orders` table and check its comments
# MAGIC
# MAGIC 1. Run **Create the synthetic orders table**: it writes five synthetic orders to `<catalog>.<schema>.orders`, adds the table and column comments, then prints them with `DESCRIBE TABLE`.
# MAGIC 2. Check the printed comments: each one should explain its table or column, and the `status` comment must say that only paid orders are revenue.
# MAGIC
# MAGIC The cell replaces any existing table named `orders` in that schema. Run it only in your own personal scratch schema, never in a shared one.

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
# MAGIC ## Step 3 — Run the sanity query and note the reference result
# MAGIC
# MAGIC Run **Expected answer for monthly paid revenue** and keep its output: every Genie answer is compared with it.
# MAGIC
# MAGIC Expected rows: `2026-01` EUR 100, `2026-02` EUR 250 and `2026-04` EUR 120. The March refund and the May pending order give no row.
# MAGIC
# MAGIC Why only three months appear: LESSON.md, section "Define the metric before asking the question".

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
# MAGIC ## Step 4 — Create the Genie Agent
# MAGIC
# MAGIC This step and the next three are done in the workspace UI, not in the notebook.
# MAGIC
# MAGIC 1. Open **Genie Agents → New** from the workspace sidebar.
# MAGIC 2. Take only the `orders` table of your lab schema as the source. Then click **Create**.
# MAGIC 3. Read the context suggestions that Genie Code offers, and only then decide what to accept.
# MAGIC 4. The data sources of the agent can be edited later: **Configure → Data**.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Add two instructions and one SQL example
# MAGIC
# MAGIC 1. Open **Configure** and add two short instructions. One is the revenue definition: only orders with `status = 'paid'` count, and `amount` is in EUR.
# MAGIC 2. Under **Examples**, add the query below as a SQL example, with `YOUR_CATALOG` and `YOUR_SCHEMA` replaced by your two widget values. Keep the backticks.
# MAGIC
# MAGIC ```sql
# MAGIC SELECT date_format(order_date, 'yyyy-MM') AS month, sum(amount) AS revenue_eur
# MAGIC FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.orders
# MAGIC WHERE status = 'paid'
# MAGIC GROUP BY date_format(order_date, 'yyyy-MM')
# MAGIC ORDER BY month
# MAGIC ```
# MAGIC
# MAGIC Paste nothing else there: the `CREATE OR REPLACE TABLE` cell of this notebook is setup code and does not belong in **Examples**.
# MAGIC
# MAGIC Then save the agent.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Ask three questions and review the generated SQL
# MAGIC
# MAGIC Ask three questions in Chat mode, for example the ones below. Each time, open the SQL that Genie generated and check it against the expected result:
# MAGIC
# MAGIC 1. “What is total paid revenue?” — EUR 470 in total.
# MAGIC 2. “Show paid revenue by month” — EUR 100, 250 and 120 for 2026-01, 2026-02 and 2026-04, as in the notebook output.
# MAGIC 3. “How many orders are pending?” — 1.
# MAGIC
# MAGIC For every statement, look at which table it reads, what it filters on and how it groups. For a revenue question, the SQL must contain `status = 'paid'`.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 7 — Flag a weak answer and refine one instruction
# MAGIC
# MAGIC 1. Use the feedback control on one answer: the incorrect or weak one, or, when all three are fine, the least clear one. Write down the correction you would make for it.
# MAGIC 2. Modify a single instruction or example, leaving everything else as it is. Ask the identical question again, and also run the pending count once more.
# MAGIC
# MAGIC Which part of the context to change: LESSON.md, section "Build and reuse a small reference set".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 8 — Write the review in a final Markdown cell
# MAGIC
# MAGIC Add a Markdown cell at the end of the notebook and complete it. Write a placeholder for the agent name, never its real workspace name.
# MAGIC
# MAGIC - Agent name: `<genie-agent>`
# MAGIC - Questions asked:
# MAGIC - Generated SQL correct for each question (yes or no, and what was wrong):
# MAGIC - Weak answer flagged, and the instruction added or refined after the review:
# MAGIC - Access limitation met, if any:

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Keep the notebook outputs in the workspace, and submit the final Markdown cell with:
# MAGIC
# MAGIC - `<genie-agent>` in place of the agent name.
# MAGIC - The three questions.
# MAGIC - Whether the generated SQL was correct, question by question.
# MAGIC - One instruction added or refined after the review.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Nothing to delete now: later topics still need both objects, since topic 04 calls the agent and topics 05, 07 and 13 read `orders`. Keep both, and note the agent ID for topic 04.
# MAGIC
# MAGIC When those topics are done and you no longer need the objects, delete the agent from its **⋮** menu and uncomment the cell below to drop the table. Keep your schema.
# MAGIC
# MAGIC Each deletion needs the ownership or the privileges for it.

# COMMAND ----------
# DBTITLE 1,Drop the orders table once later topics are done
# spark.sql(f"DROP TABLE IF EXISTS {orders}")
