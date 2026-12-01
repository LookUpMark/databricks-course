# Databricks notebook source
# Worked solution for Assignment 02. Data is synthetic and created in your schema.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 02 — worked solution
# MAGIC
# MAGIC The assignment code with a note on each output, then an example deliverable with redacted paths. Type your catalog and personal scratch schema into the two widgets before you run the cells.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
# `re` is used by the identifier check in the next cell.
import re

# Creates the `catalog` and `schema` text widgets with empty defaults: the validation cell rejects an empty value.
dbutils.widgets.text("catalog", "")
dbutils.widgets.text("schema", "")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: none when both widgets hold simple SQL identifiers; otherwise the cell raises `ValueError`.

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
# MAGIC %md
# MAGIC Expected output: `Using schema: <your scratch schema>`.

# COMMAND ----------
# DBTITLE 1,Set the schema context
# Quoted schema name, reused by every cell below.
fq_schema = f"`{catalog}`.`{schema}`"
# Sets the current schema, then prints the schema that Spark reports.
spark.sql(f"USE {fq_schema}")
print(f"Using schema: {spark.sql('SELECT current_schema()').first()[0]}")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: the `DESCRIBE EXTENDED` result of `sample_features`, with the columns `id`, `value` and `label` and the information that reports the table as managed.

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
# MAGIC Expected output: the privileges on the schema, or the line `Could not inspect grants. Check the schema Permissions tab or ask its owner.` when the listing is denied.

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
# MAGIC Expected output: `Hello from a UC Volume`, then `Table: <catalog>.<schema>.sample_features` and `Volume: <catalog>.<schema>.playbook_files`, with your widget values in place of the placeholders.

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
# MAGIC ## Cleanup
# MAGIC
# MAGIC Not part of the exercise: topic 10 uses `hello.txt` as an input, so keep `playbook_files` and its file until that lab is done. With the lab over and your evidence saved, uncomment and run the cell: it drops `sample_features` and `playbook_files` and leaves your schema in place. If the drop is denied, ask the owner of the Volume or an administrator.

# COMMAND ----------
# DBTITLE 1,Drop the assignment table and Volume
# Uncomment when cleanup is authorized:
# spark.sql(f"DROP TABLE IF EXISTS {table}")
# spark.sql(f"DROP VOLUME IF EXISTS {volume}")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative only: take the values from your own run.
# MAGIC
# MAGIC - Redacted paths of the two objects:

# MAGIC   ```text
# MAGIC   <catalog>.<schema>.sample_features
# MAGIC   /Volumes/<catalog>/<schema>/playbook_files/hello.txt
# MAGIC   ```

# MAGIC - The Volume file reads back `Hello from a UC Volume`.
# MAGIC - Why a managed table: it suits scratch and curated data because Unity Catalog manages its storage lifecycle and metadata.
