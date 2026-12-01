# Databricks notebook source
# Assignment 02 — Unity Catalog.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 02 — Unity Catalog
# MAGIC
# MAGIC Write a managed table and a Volume in your personal scratch schema, check both, and note their redacted paths.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Required: Unity Catalog-compatible compute; an assigned catalog and a personal scratch schema, never a production schema. On them you need `USE CATALOG`, `USE SCHEMA`, `CREATE TABLE` and `CREATE VOLUME`; `READ VOLUME` and `WRITE VOLUME` come with ownership or grants.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Open the catalog and set the widgets
# MAGIC
# MAGIC 1. From the left sidebar, open **Catalog** and pick your assigned catalog; keep the context it shows in mind.
# MAGIC 2. Run **Create the catalog and schema widgets**, then type the catalog and your personal scratch schema into the `catalog` and `schema` widgets at the top of the notebook.
# MAGIC 3. Simple SQL identifiers only: letters, digits and underscores.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
# `re` is used by the identifier check in the next cell.
import re

# Creates the `catalog` and `schema` text widgets with empty defaults: the validation cell rejects an empty value.
dbutils.widgets.text("catalog", "")
dbutils.widgets.text("schema", "")
# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Validate the names and set the schema context
# MAGIC
# MAGIC 1. Run **Validate the catalog and schema names**: an empty widget or a name that is not a simple SQL identifier stops it with `ValueError`.
# MAGIC 2. Run **Set the schema context** and check the printed `Using schema:` line: with the catalog widget it gives your fully qualified schema. Keep the real names in workspace notes only.
# MAGIC
# MAGIC Privileges behind a denied step: LESSON.md, section "Map privileges to actions".

# COMMAND ----------
# DBTITLE 1,Validate the catalog and schema names
# Reads both widgets without surrounding whitespace; nothing is written before the two checks below pass.
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
# A simple SQL identifier: a letter or underscore first, then letters, digits or underscores.
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# An empty or malformed name stops the notebook before any write.
if not catalog or not schema:
    raise ValueError("Set both catalog and personal scratch schema widgets before writing.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("Catalog and schema must be simple SQL identifiers (letters, digits, underscores).")

# COMMAND ----------
# DBTITLE 1,Set the schema context
# Quoted schema name, reused by every cell below.
fq_schema = f"`{catalog}`.`{schema}`"
# Sets the current schema, then prints the schema that Spark reports.
spark.sql(f"USE {fq_schema}")
print(f"Using schema: {spark.sql('SELECT current_schema()').first()[0]}")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — Create the schema if it is missing
# MAGIC
# MAGIC 1. Schema already there, and you may use it: nothing to do.
# MAGIC 2. Missing, and you hold `CREATE SCHEMA` on the catalog: create it yourself.
# MAGIC    - Clicks: **Catalog → your catalog → Create schema**
# MAGIC    - Enter your unique lab schema name, then save.
# MAGIC 3. Lacking `CREATE SCHEMA`, you need an administrator to create the schema. Do not use a production schema.
# MAGIC 4. Run **Set the schema context** again and confirm the printed schema.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Create the managed table
# MAGIC
# MAGIC 1. Run **Create a managed table with synthetic rows**: it writes 100 rows into `sample_features`, then shows its `DESCRIBE EXTENDED` result.
# MAGIC 2. In that result, check that the table is under your catalog and schema, that its type is managed, and that it has the columns `id`, `value` and `label`.
# MAGIC 3. Each run replaces an existing `sample_features`: rerun only in your own schema, on this assignment's table, and only if you own it or may replace it.
# MAGIC
# MAGIC Rerun rules: LESSON.md, section "Plan reruns and downstream use".

# COMMAND ----------
# DBTITLE 1,Create a managed table with synthetic rows
# Fully qualified name of the assignment table.
table = f"{fq_schema}.`sample_features`"
# 100 synthetic rows with an id, a value and a label.
data = [(i, round(i / 100, 4), f"synthetic_row_{i}") for i in range(100)]
# Overwrite mode: each run replaces an existing `sample_features` table in this schema.
spark.createDataFrame(data, ["id", "value", "label"]).write.mode("overwrite").saveAsTable(table)
# `DESCRIBE EXTENDED` lists the columns and identifies the table as managed, in at most 50 untruncated rows.
spark.sql(f"DESCRIBE EXTENDED {table}").show(50, truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Inspect the grants
# MAGIC
# MAGIC 1. Run **Inspect grants when permitted** and review the privileges it returns for the schema.
# MAGIC 2. If it prints `Could not inspect grants`, note the identity, the denied operation and the error class, then ask the workspace administrator for the needed catalog and schema permissions.
# MAGIC 3. The other place to look is the Permissions tab of the schema, or the catalog Permissions panel.
# MAGIC 4. Nothing from the error that identifies the workspace goes into shared notes.

# COMMAND ----------
# DBTITLE 1,Inspect grants when permitted
from pyspark.errors import AnalysisException

# Lists the grants on the schema, which can be denied even when the writes work.
try:
    spark.sql(f"SHOW GRANTS ON SCHEMA {fq_schema}").show(truncate=False)
# A denied listing does not stop the notebook: the cell prints a hint instead.
except AnalysisException:
    print("Could not inspect grants. Check the schema Permissions tab or ask its owner.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Create the Volume and write the file
# MAGIC
# MAGIC 1. Run **Create and use a governed Volume**: it creates `playbook_files`, writes `hello.txt`, reads the file back and prints the names of the table and the Volume.
# MAGIC 2. In Catalog Explorer, open your catalog, then your scratch schema and then `playbook_files`: `hello.txt` must be in its file list.
# MAGIC 3. Expected path: `/Volumes/<catalog>/<schema>/playbook_files/hello.txt`; each `<...>` item is the widget value you typed, and the brackets never appear in the real path.

# COMMAND ----------
# DBTITLE 1,Create and use a governed Volume
# Creates the Volume only when it does not exist yet; an existing Volume is left as it is.
volume = f"{fq_schema}.`playbook_files`"
spark.sql(f"CREATE VOLUME IF NOT EXISTS {volume}")
# Path of the Volume, built from the two widget values.
volume_path = f"/Volumes/{catalog}/{schema}/playbook_files"
# Writes `hello.txt` there, replacing it on each run, then reads it back.
dbutils.fs.put(f"{volume_path}/hello.txt", "Hello from a UC Volume", overwrite=True)
print(dbutils.fs.head(f"{volume_path}/hello.txt"))
# Prints the fully qualified names of the two objects; keep the real values in workspace notes only.
print(f"Table: {catalog}.{schema}.sample_features")
print(f"Volume: {catalog}.{schema}.playbook_files")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a Markdown cell below this one and record:
# MAGIC
# MAGIC - The two redacted paths, one per line:

# MAGIC   ```text
# MAGIC   <catalog>.<schema>.sample_features
# MAGIC   /Volumes/<catalog>/<schema>/playbook_files/hello.txt
# MAGIC   ```

# MAGIC - One sentence on why a managed table suits scratch or curated data.
# MAGIC
# MAGIC Keep the executed cells in the workspace, with the real names and the details of any denied operation; shared notes get only the redacted items above.
# MAGIC
# MAGIC Self-check questions before you write it: LESSON.md, section "Check your work".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Not now: topic 10 uses `hello.txt` as an input, so keep `playbook_files` and its file until that lab is over. After it, and once your evidence is saved, uncomment and run **Drop the assignment table and Volume**. It removes only `sample_features` and `playbook_files` and keeps your schema; if the drop is denied, ask the owner of the Volume or an administrator.

# COMMAND ----------
# DBTITLE 1,Drop the assignment table and Volume
# Uncomment when cleanup is authorized:
# spark.sql(f"DROP TABLE IF EXISTS {table}")
# spark.sql(f"DROP VOLUME IF EXISTS {volume}")
