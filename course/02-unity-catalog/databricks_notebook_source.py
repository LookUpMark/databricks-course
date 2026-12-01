# Databricks notebook source
# Assignment 02 — Unity Catalog.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 02 — Unity Catalog
# MAGIC
# MAGIC Enter your assigned catalog and personal scratch schema. Empty defaults
# MAGIC intentionally prevent accidental writes to a shared/default schema.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Choose a managed table or Volume based on how consumers will access data.
# MAGIC - Explain how object names, ownership and grants control each step.
# MAGIC - Verify the table and file independently and plan their handoff.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Attach Unity Catalog compatible compute. In Catalog Explorer, verify your assigned catalog and personal scratch schema. Enter both names explicitly before running a write. The notebook creates `sample_features` and `playbook_files` in that schema.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Choose by access pattern and ownership
# MAGIC
# MAGIC A table has a row and column contract. A SQL consumer can select a subset of columns, aggregate by a key or inspect metadata through the catalog. In this example, `sample_features` contains 100 synthetic rows with the columns `id`, `value`, and `label`. Use a Volume when the consumer needs a file such as a CSV, JSON document or model asset at a path. A file in a Volume becomes queryable as a table only when a separate process reads it and publishes rows.
# MAGIC
# MAGIC A managed object ties storage management to Unity Catalog and fits a lab with a dedicated owner and cleanup lifecycle. An external object points to an organization-managed location. Before using external storage, identify the owner of the cloud location, where consumers will access the data, and who can delete the underlying files. Dropping external metadata is a distinct action from managing those files.
# MAGIC
# MAGIC Follow the name through each call. The SQL identifier is `<catalog>.<schema>.sample_features`. The file path is `/Volumes/<catalog>/<schema>/playbook_files/hello.txt`. The setup cell validates the namespace before writes. The table write uses an explicit fully qualified name, and the Volume file operation includes the namespace in the path. Review both before a rerun.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Map privileges to actions
# MAGIC
# MAGIC Resolving an object and operating on it are separate checks. A user with `USE CATALOG` and `USE SCHEMA` can reach permitted objects in the namespace. Table readers also need `SELECT`, while Volume readers need `READ VOLUME`. Creating a table or Volume delegates a different action at the schema level. Updating an existing object can require additional rights. A teammate asked to review the resulting rows and file needs read permissions appropriate to each object.
# MAGIC
# MAGIC | Operation | Evidence to collect |
# MAGIC |---|---|
# MAGIC | Resolve the schema | The notebook shows the expected scratch schema and you can locate it under the intended catalog. |
# MAGIC | Write the table | `DESCRIBE EXTENDED` identifies the result as managed and shows the expected columns. |
# MAGIC | Inspect grants | `SHOW GRANTS` or the catalog Permissions panel is visible to an authorized principal. |
# MAGIC | Write and read the Volume file | The browser shows `hello.txt` and the notebook reads the expected text. |
# MAGIC
# MAGIC Grant inspection may be restricted even when the data operation works. Record the identity, operation, and error class separately if an operation is denied. Use the exact catalog and schema only in your workspace notes. Export placeholder paths in the exercise deliverable.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Plan reruns and downstream use
# MAGIC
# MAGIC The table uses overwrite and the file write replaces `hello.txt` at the named path. Confirm the schema is yours and that each existing object is the lab artifact before repeating the write. For example, an unrelated table with the same unqualified name in another schema should stay outside the scope because the notebook uses a fully qualified identifier.
# MAGIC
# MAGIC The file is also an input for topic 10. Treat that dependency as part of the output contract and retain the Volume through the CLI exercise. A successful Volume write gives you a known read target for the CLI. Keep the table and its file evidence separate in your deliverable so a reviewer can reproduce each access check.
# MAGIC
# MAGIC When both exercises are complete, identify the two objects by fully qualified name and review cleanup with the owner. The enclosing schema can hold other assignment objects and remains the workspace for later topics.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. In **Catalog**, open the assigned catalog and scratch schema. Enter those names in the `catalog` and `schema` widgets and run the context cell.
# MAGIC 2. Run the synthetic table cell. Open `sample_features` in Catalog Explorer and compare its columns and type with `DESCRIBE EXTENDED`.
# MAGIC 3. Inspect the grants if permitted. If the operation is denied, use the Permissions panel when available and record the precise operation you could not perform.
# MAGIC 4. Run the Volume cell. Open **Catalog → assigned catalog → scratch schema → playbook_files** and verify that `hello.txt` reads `Hello from a UC Volume`.
# MAGIC 5. Identify which object you would give a SQL analyst and which one the CLI needs. Keep both data paths redacted in the deliverable.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Object names, data types, and grants
# MAGIC
# MAGIC A fully qualified object name is catalog.schema.object. Catalog and schema usage
# MAGIC privileges let you reach the object; an object privilege such as SELECT or CREATE TABLE
# MAGIC controls the operation. A table contains rows. A Volume governs path-based files such as
# MAGIC the hello.txt file below. Managed tables and Volumes let Unity Catalog manage storage and
# MAGIC lifecycle; external objects point at locations managed outside Unity Catalog.
# MAGIC
# MAGIC This lab uses a personal scratch schema and overwrites only sample_features. The
# MAGIC playbook_files Volume is retained for later labs, so the cleanup cell is not part of the
# MAGIC normal exercise.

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
    raise ValueError("Catalog and schema must be simple SQL identifiers (letters, digits, underscores).")

# COMMAND ----------
fq_schema = f"`{catalog}`.`{schema}`"
spark.sql(f"USE {fq_schema}")
print(f"Using schema: {spark.sql('SELECT current_schema()').first()[0]}")

# COMMAND ----------
# DBTITLE 1,Create a managed table with synthetic rows
table = f"{fq_schema}.`sample_features`"
data = [(i, round(i / 100, 4), f"synthetic_row_{i}") for i in range(100)]
spark.createDataFrame(data, ["id", "value", "label"]).write.mode("overwrite").saveAsTable(table)
spark.sql(f"DESCRIBE EXTENDED {table}").show(50, truncate=False)

# COMMAND ----------
# DBTITLE 1,Inspect grants when permitted
from pyspark.errors import AnalysisException

try:
    spark.sql(f"SHOW GRANTS ON SCHEMA {fq_schema}").show(truncate=False)
except AnalysisException:
    print("Could not inspect grants. Check the schema Permissions tab or ask its owner.")

# COMMAND ----------

# DBTITLE 1,Create and use a governed Volume
volume = f"{fq_schema}.`playbook_files`"
spark.sql(f"CREATE VOLUME IF NOT EXISTS {volume}")
volume_path = f"/Volumes/{catalog}/{schema}/playbook_files"
dbutils.fs.put(f"{volume_path}/hello.txt", "Hello from a UC Volume", overwrite=True)
print(dbutils.fs.head(f"{volume_path}/hello.txt"))
print(f"Table: {catalog}.{schema}.sample_features")
print(f"Volume: {catalog}.{schema}.playbook_files")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Check that the table is managed and in the assigned schema, then independently read `hello.txt`. Explain why observing one successful read does not prove access to the other object.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Record redacted managed-table and volume paths. Explain when
# MAGIC you would use managed storage for scratch data. Keep the volume through topic 10.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Run only after saving evidence. This drops only this assignment's named
# MAGIC table and volume, not the personal schema. Volume drop may require owner
# MAGIC privileges.

# COMMAND ----------
# Uncomment when cleanup is authorized:
# spark.sql(f"DROP TABLE IF EXISTS {table}")
# spark.sql(f"DROP VOLUME IF EXISTS {volume}")
