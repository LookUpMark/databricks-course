# Databricks notebook source
# Worked solution for Assignment 11. Table rows are synthetic examples only.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 11 — worked solution
# MAGIC
# MAGIC The assignment code with its expected output, then an example deliverable for the Free Edition path with a
# MAGIC newly created project.

# COMMAND ----------
# DBTITLE 1,Create the widgets
# Six text widgets: source catalog and schema, destination names, and the Lakebase database.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
dbutils.widgets.text("destination_catalog", defaultValue="")
dbutils.widgets.text("destination_schema", defaultValue="")
dbutils.widgets.text("destination_table", defaultValue="lakebase_source_synced")
dbutils.widgets.text("lakebase_database", defaultValue="databricks_postgres")
# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: none with valid values; otherwise a `ValueError` that says what to set.
# MAGIC

# COMMAND ----------
# DBTITLE 1,Read and validate the widget values
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
# A blank destination catalog or schema falls back to the source catalog or schema.
destination_catalog = dbutils.widgets.get("destination_catalog").strip() or catalog
destination_schema = dbutils.widgets.get("destination_schema").strip() or schema
destination_table = dbutils.widgets.get("destination_table").strip()
lakebase_database = dbutils.widgets.get("lakebase_database").strip()

import re

identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# Catalog, schema and table names must be simple identifiers, for example without dots or spaces.
if any(
    not identifier.fullmatch(value)
    for value in (catalog, schema, destination_catalog, destination_schema, destination_table)
):
    raise ValueError("Set catalog/schema from topic 02 and simple destination catalog, schema, and table identifiers.")
if not lakebase_database:
    raise ValueError("Set lakebase_database to the database selected for the project.")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: five printed lines, from `Verified source Unity Catalog table:` to
# MAGIC `Sync mode: On-demand → Snapshot; primary key: user_id (Unique)`, then a table of the three rows.
# MAGIC

# COMMAND ----------
# DBTITLE 1,Create a synthetic Unity Catalog source table
source_table = f"`{catalog}`.`{schema}`.lakebase_source"
fixture = """
SELECT * FROM VALUES
  (1, 'power_user', 0.92, DATE '2026-11-20'),
  (2, 'casual',     0.35, DATE '2026-11-21'),
  (3, 'power_user', 0.88, DATE '2026-11-22')
AS t(user_id, segment, engagement_score, last_seen_date)
"""
# Creates the source table only when it does not exist yet; nothing is created in Lakebase here.
spark.sql(f"""
CREATE TABLE IF NOT EXISTS {source_table}
USING DELTA
COMMENT 'SYNTHETIC DEMO DATA. Example UC source for a Lakebase snapshot.'
AS {fixture}
""")

# Compares the stored table with the fixture: same schema and exactly the three rows, or the cell stops.
expected = spark.sql(fixture)
source = spark.table(source_table)
expected_rows = expected.orderBy("user_id").collect()
if (
    source.schema.simpleString() != expected.schema.simpleString()
    or source.orderBy("user_id").take(len(expected_rows) + 1) != expected_rows
):
    raise ValueError(
        f"{source_table} already contains different data or has a different schema. "
        "Use a personal lab schema without that table before creating a sync."
    )
# The names to enter in the synced-table dialog and to record.
print(f"Verified source Unity Catalog table: {catalog}.{schema}.lakebase_source")
print(f"Destination Unity Catalog table: {destination_catalog}.{destination_schema}.{destination_table}")
print(f"Lakebase Postgres database: {lakebase_database}")
print(f"Postgres table: {destination_schema}.{destination_table}")
print("Sync mode: On-demand → Snapshot; primary key: user_id (Unique)")
# The rows to compare with the Postgres result.
source.orderBy("user_id").show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative values; take the real ones from your own run.
# MAGIC
# MAGIC | Field | Example |
# MAGIC |---|---|
# MAGIC | Project path | Newly created Free Edition project |
# MAGIC | Project | `<project>` (`lakebase-course` here) |
# MAGIC | Branch | `production` |
# MAGIC | Database | `databricks_postgres` |
# MAGIC | Source Unity Catalog table | `<catalog>.<schema>.lakebase_source` |
# MAGIC | Synced Unity Catalog table | `<catalog>.<schema>.lakebase_source_synced` (default widgets) |
# MAGIC | Postgres table | `<schema>.lakebase_source_synced` |
# MAGIC | Sync mode and key | On-demand → Snapshot; `user_id` as a unique primary key |

# COMMAND ----------
# MAGIC %md
# MAGIC Example project path, Free Edition with an empty list from `databricks postgres list-projects`:
# MAGIC
# MAGIC 1. App switcher → **Lakebase App** → **New project**, **Display name** `Lakebase Course`.
# MAGIC 2. The dialog derived the resource name `projects/lakebase-course`, recorded as `<project>` in the notes.
# MAGIC 3. The suggested Postgres version was kept; the region is the workspace's.
# MAGIC 4. The new project then had a `databricks_postgres` database and a `production` branch, and
# MAGIC    `databricks postgres list-projects` listed it.
# MAGIC 5. Then `databricks postgres list-branches projects/<PROJECT_ID>` for that project.

# COMMAND ----------
# MAGIC %md
# MAGIC The sync was created in Catalog Explorer from the source table (**Create** → **Synced table**) with the
# MAGIC printed destination, that project, `production`, `databricks_postgres`, **On-demand** → **Snapshot**, a new
# MAGIC pipeline and `user_id` as the unique primary key.
# MAGIC
# MAGIC In this example the initial sync completed, and the SQL Editor of that database then returned the three
# MAGIC source rows for:
# MAGIC
# MAGIC ```sql
# MAGIC SELECT user_id, segment, engagement_score, last_seen_date
# MAGIC FROM "<destination_schema>"."<destination_table>"
# MAGIC ORDER BY user_id;
# MAGIC ```

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example answer to the written step
# MAGIC
# MAGIC A synced table is a read-only app-facing copy of lakehouse data: the user profiles would be served from
# MAGIC the synced table. Preferences and latest-interaction records stay in an app-owned operational Postgres
# MAGIC table, the source of truth.
