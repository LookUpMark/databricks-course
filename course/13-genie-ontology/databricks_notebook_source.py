# Databricks notebook source
# Assignment 13 — Genie Ontology (context layer for AI agents).
# Inventories synthetic UC data and inspects metadata that can inform Genie One.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 13 — Genie Ontology
# MAGIC
# MAGIC Inspect the comments of the topic 03 `orders` table, ask Genie One and Genie Code for the same monthly revenue, and collect the evidence listed under Deliverable.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Required: the `catalog` and `schema` widgets set to your personal schema from Assignment 02, the one that holds the topic 03 `orders` table.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Set the catalog and schema widgets
# MAGIC
# MAGIC 1. Run **Create the catalog and schema widgets**, then type the catalog and the personal schema that hold the topic 03 `orders` table into `catalog` and `schema`.
# MAGIC 2. Run **Read and validate the widget values**: no output means both values were accepted; a `ValueError` means a widget is empty or holds a value that is not a simple SQL identifier.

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
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not _IDENTIFIER.fullmatch(catalog) or not _IDENTIFIER.fullmatch(schema):
    raise ValueError(
        "Set catalog and schema widgets to simple Unity Catalog identifiers before inspecting topic 03 data."
    )

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Inspect the `orders` table and its comments
# MAGIC
# MAGIC 1. Run **Inspect the topic 03 table and its comments**: it lists the tables and the views of the schema, then describes `orders` with the comments on its columns and on the table.
# MAGIC 2. In **Catalog Explorer**, open the catalog and the schema of the widgets, then select `orders`.
# MAGIC 3. Read its description and its column comments, and compare them with the notebook output: both should mark the data as synthetic and count only paid orders as revenue.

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
# MAGIC ## Step 3 — Check the certification status of `orders`
# MAGIC
# MAGIC Stay on the `orders` page in Catalog Explorer and only look.
# MAGIC
# MAGIC 1. Note whether a certification label or status is shown, and what it says.
# MAGIC 2. If no certification control is visible, record that it was unavailable.
# MAGIC 3. Do not certify this table: its rows are synthetic.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Ask Genie One for the monthly paid revenue
# MAGIC
# MAGIC 1. Open **Genie One** from the workspace navigation; if it or `orders` is unavailable to you, record that and skip this step.
# MAGIC 2. Ask the question below and compare with the topic 03 reference result: EUR 100, 250 and 120 for January, February and April 2026.
# MAGIC 3. Open any SQL or citations shown and look for the `status = 'paid'` filter; record a feature that is unavailable.
# MAGIC 4. Every order counted as revenue? Open the query, ask again with the exact words “paid revenue”, and record both prompts and queries if it changes.
# MAGIC
# MAGIC ```text
# MAGIC What was the monthly paid revenue in EUR?
# MAGIC ```

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Ask Genie Code in a separate notebook or SQL editor
# MAGIC
# MAGIC 1. Open a separate notebook or the SQL editor, and start **Genie Code** there. If it is not available to you, record that.
# MAGIC 2. Ask it what the `orders` table means, or for a query that returns the monthly paid revenue.
# MAGIC 3. Read the generated code before you run it: which table it reads, and whether a revenue query filters to `status = 'paid'` and groups by month.
# MAGIC 4. If the code counts every order as revenue, ask again with the exact words “paid revenue” and record both prompts and both versions of the code.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Fill in the review table
# MAGIC
# MAGIC Add a Markdown cell below this one, copy the table and fill in the last two columns, one per product. Write an unavailable product as such.
# MAGIC
# MAGIC | Review question | Evidence to record | Genie One | Genie Code |
# MAGIC |---|---|---|---|
# MAGIC | Was the table discoverable? | The source named, or none. | | |
# MAGIC | Was paid revenue calculated correctly? | The `status = 'paid'` filter and the amounts. | | |
# MAGIC | Was the source of the definition shown? | SQL, citation or context shown. | | |
# MAGIC | Did the two surfaces differ? | Output, permissions, context or features. | | |

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 7 — Write the discrepancy and the certification note
# MAGIC
# MAGIC In the same Markdown cell, below the table, write:
# MAGIC
# MAGIC 1. The discrepancy between the two products. An apparent conflict is a hypothesis unless the product displayed its source.
# MAGIC 2. Why the table must not be certified: its rows are generated samples, not quality-reviewed business data.
# MAGIC 3. The Step 2 comment check and the Step 3 certification status.
# MAGIC
# MAGIC Keep to what you saw directly: a match with the reference values does not tell which context a product used. Synthetic data only, and no workspace names or IDs.
# MAGIC
# MAGIC **Your answer:**

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 8 — Plan the definition of a maintained measure
# MAGIC
# MAGIC Add a Markdown cell below this one with the first half of a release plan for monthly paid revenue as a real measure. Plan only: create no Page, metric view or domain, and do not change or certify `orders`.
# MAGIC
# MAGIC 1. Owner and authoritative source.
# MAGIC 2. The measure: grain, date field, units, exclusions, assumptions, the rule for refunds and months without paid rows.
# MAGIC 3. Artifacts: a metric view, a Page, and the access readers need.
# MAGIC
# MAGIC Why each part matters: LESSON.md, section "Plan how to publish a maintained definition".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 9 — Plan how the measure is verified
# MAGIC
# MAGIC In the same Markdown cell, add the second half:
# MAGIC
# MAGIC 1. Approved questions: one total, one grouping, and one field the table does not hold.
# MAGIC 2. The review: asked as an intended reader, and asked again after a change to the definition or to a report.
# MAGIC 3. Older assets that still carry the old definition: who uses them, and how to replace or retire them.
# MAGIC
# MAGIC **Your answer:**

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Keep the notebook outputs in the workspace, and submit the two Markdown cells of Steps 6 to 9 with:
# MAGIC
# MAGIC - The comment check of Step 2 and the certification status of Step 3, recorded in the Step 7 cell, or the note that the control was unavailable.
# MAGIC - The Genie One answer and SQL review and the Genie Code observation, kept apart in the review table of Step 6, with the availability of each product.
# MAGIC - The discrepancy and the certification note of Step 7.
# MAGIC - The release plan of Steps 8 and 9.
# MAGIC
# MAGIC In all of it, use synthetic data only and keep workspace names, IDs and real output out.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Nothing to remove: this inspection creates no objects. Keep `orders` until every topic that reads it is done, then drop it following the cleanup of topic 03.
