# Databricks notebook source
# Worked solution for Assignment 13. All rows are synthetic examples.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 13 — worked solution
# MAGIC
# MAGIC The two widget cells and the inventory cells with their expected output. The review notes and the release plan below are examples only: Genie One and Genie Code are used in the workspace UI.

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: none from the two widget cells below. An empty widget, or a value that is not a simple identifier, raises `ValueError`.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
# Two text widgets with an empty default: the catalog and the schema that hold the topic 03 `orders` table.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------
# DBTITLE 1,Read and validate the widget values
# Reads and trims both widget values on every run.
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()

import re

# A value that is empty or not a simple SQL identifier raises `ValueError`.
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("Set catalog and your personal Assignment 02 schema widgets to simple identifiers.")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: the tables and the views of the schema, then the description of `orders` with the comments that mark its rows as synthetic and count only paid orders as revenue.

# COMMAND ----------
# DBTITLE 1,Inspect the topic 03 table and its comments
# `src` is the backticked `<catalog>`.`<schema>` of the topic 03 table; the three statements below only read.
src = f"`{catalog}`.`{schema}`"
# Lists the tables and then the views of the schema.
spark.sql(f"SHOW TABLES IN {src}").show(truncate=False)
spark.sql(f"SHOW VIEWS IN {src}").show(truncate=False)
# Prints up to 80 rows of the extended description of `orders` with its comments; long lines stay whole.
spark.sql(f"DESCRIBE TABLE EXTENDED {src}.orders").show(80, truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Example notes, not evidence; mark an unavailable product as such.
# MAGIC
# MAGIC | Review question | Genie One | Genie Code |
# MAGIC |---|---|---|
# MAGIC | Was the table discoverable? | `orders`, the personal schema | `orders` |
# MAGIC | Was paid revenue calculated correctly? | EUR 100, 250, 120, `status = 'paid'` shown | Draft SQL with the filter, by month |
# MAGIC | Was the source of the definition shown? | Generated SQL, no citation | Draft SQL only |
# MAGIC | Did the two surfaces differ? | SQL shown vs draft only | One draft counted pending orders (hypothetical) |
# MAGIC
# MAGIC Certification: not done — synthetic sample rows.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example answer to the written step
# MAGIC
# MAGIC Release plan for monthly paid revenue; the decisions are illustrative.
# MAGIC
# MAGIC - Owner and source: the owner of the orders data product and its `orders` table.
# MAGIC - Measure: the sum of `amount` for rows with `status = 'paid'`, in EUR, one row per month of `order_date`. Refund rows are excluded and never reduce the total; a month without paid rows shows zero.
# MAGIC - Artifacts: a metric view for the measure and its month dimension, and a Page that explains the term.
# MAGIC - Reader access: listed before publishing and tested as an intended reader.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example verification of the same definition
# MAGIC
# MAGIC - Approved questions: a total, a grouping by month, and a field the table does not hold.
# MAGIC - Review: the same questions again after a change to the definition or to a report, asked as an intended reader so that a permission problem is told apart from a semantics problem.
# MAGIC - Older assets that count every order as revenue: listed with their consumers, then replaced or deprecated through their owners.
