# Databricks notebook source
# Worked solution for Assignment 11. Table rows are synthetic examples only.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 11 — Worked solution
# MAGIC
# MAGIC Example Free Edition path: a new account may return an empty list from
# MAGIC `databricks postgres list-projects`. Free Edition allows one project per account, so create it
# MAGIC only when that command succeeds with an empty list. In the UI, open the app switcher →
# MAGIC **Lakebase App** → **New project**. Set **Display name** to `Lakebase Course` and verify the
# MAGIC generated resource name shown in the dialog (for example, `projects/lakebase-course`).
# MAGIC Keep the suggested Postgres version; the workspace determines the region. A new project
# MAGIC includes a `production` branch and a `databricks_postgres` database. Confirm the actual project
# MAGIC ID in the UI or project list. Alternatively, from the repository root, run
# MAGIC `databricks postgres create-project lakebase-course --json '@course/11-lakebase/project-request.json'`,
# MAGIC then list projects again. Reuse the project if one is already listed. In a shared course
# MAGIC workspace, use only an assigned project and do not create one unless authorized. If listing
# MAGIC fails or Lakebase is unavailable, record that limitation and continue with the synthetic UC
# MAGIC exercise. Never invent project IDs, branches, or synced tables.

# COMMAND ----------
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
dbutils.widgets.text("destination_catalog", defaultValue="")
dbutils.widgets.text("destination_schema", defaultValue="")
dbutils.widgets.text("destination_table", defaultValue="lakebase_source_synced")
dbutils.widgets.text("lakebase_database", defaultValue="databricks_postgres")
# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
destination_catalog = dbutils.widgets.get("destination_catalog").strip() or catalog
destination_schema = dbutils.widgets.get("destination_schema").strip() or schema
destination_table = dbutils.widgets.get("destination_table").strip()
lakebase_database = dbutils.widgets.get("lakebase_database").strip()

import re

identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if any(
    not identifier.fullmatch(value)
    for value in (catalog, schema, destination_catalog, destination_schema, destination_table)
):
    raise ValueError(
        "Set catalog/schema from topic 02 and simple destination catalog, schema, and table identifiers."
    )
if not lakebase_database:
    raise ValueError("Set lakebase_database to the database selected for the project.")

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
spark.sql(f"""
CREATE TABLE IF NOT EXISTS {source_table}
USING DELTA
COMMENT 'SYNTHETIC DEMO DATA. Example UC source for a Lakebase snapshot.'
AS {fixture}
""")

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
print(f"Verified source Unity Catalog table: {catalog}.{schema}.lakebase_source")
print(f"Destination Unity Catalog table: {destination_catalog}.{destination_schema}.{destination_table}")
print(f"Lakebase Postgres database: {lakebase_database}")
print(f"Postgres table: {destination_schema}.{destination_table}")
print("Sync mode: On-demand → Snapshot; primary key: user_id (Unique)")
source.orderBy("user_id").show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC | Field | Value to record |
# MAGIC |---|---|
# MAGIC | Project | The actual resource ID shown in the Lakebase App; Free Edition reuses its one project |
# MAGIC | Branch | `production` for a new project, or the assigned branch |
# MAGIC | Database | `databricks_postgres` for a new project, or the assigned database |
# MAGIC | Source Unity Catalog table | `<catalog>.<schema>.lakebase_source` |
# MAGIC | Synced Unity Catalog table | `<destination_catalog>.<destination_schema>.<destination_table>` |
# MAGIC | Postgres table | `<destination_schema>.<destination_table>` in the selected database |
# MAGIC | Sync mode and key | On-demand → Snapshot; `user_id` as a unique primary key |
# MAGIC
# MAGIC The Python cells create and verify only the synthetic Unity Catalog source table. They do not
# MAGIC create the project or sync. If authorized, open the source in Catalog Explorer and choose
# MAGIC **Create** → **Synced table**. Use the destination catalog, schema and table printed above.
# MAGIC Select the assigned project, branch, and database; choose **On-demand** → **Advanced settings**
# MAGIC → **Snapshot**, **Create new** pipeline, and `user_id` as the unique primary key. Create it
# MAGIC only when authorized. Wait for the initial sync to finish, then use that database's SQL Editor:
# MAGIC
# MAGIC ```sql
# MAGIC SELECT * FROM "<destination_schema>"."<destination_table>";
# MAGIC ```
# MAGIC Record the real project/table status in the workspace, using redacted placeholders in shared
# MAGIC notes. If you skipped the sync, record why.
# MAGIC
# MAGIC A synced table is a read-only app-facing copy of lakehouse data. Operational Postgres records
# MAGIC remain in Postgres when it is the system of record.
