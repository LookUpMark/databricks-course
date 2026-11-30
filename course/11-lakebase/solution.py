# Databricks notebook source
# Worked solution for Assignment 11. Table rows are synthetic examples only.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 11 — Worked solution
# MAGIC
# MAGIC Example Free Edition path: a new account may return an empty list from
# MAGIC `databricks postgres list-projects`. Free Edition allows one project per account, so create it
# MAGIC only when the list is successfully empty. In the UI, open the workspace app switcher →
# MAGIC **Lakebase Postgres** → **New project**. For **Project name**, use `lakebase-course` (lowercase
# MAGIC first; lowercase letters, numbers, and hyphens only). If a separate **Display name** field is
# MAGIC shown, it can contain a friendly name such as `Lakebase Course`. Keep the suggested Postgres
# MAGIC version; the workspace determines the region. Click **Create project** and wait for completion.
# MAGIC The new project includes a `production` branch and `databricks_postgres` database. Confirm its
# MAGIC actual project ID in the UI or project list. Alternatively, from the repository
# MAGIC root, run `databricks postgres create-project lakebase-course --json '@course/11-lakebase/project-request.json'`,
# MAGIC then list projects again. Reuse the project if one is already listed. In a shared course
# MAGIC workspace, use only an assigned project and do not create one unless authorized. If listing
# MAGIC fails or Lakebase is unavailable, record that limitation and continue with the synthetic UC
# MAGIC exercise. Never invent project IDs, branches, or synced tables.

# COMMAND ----------
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()

import re

identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("Set catalog and your personal Assignment 02 schema widgets to simple identifiers.")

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
print(f"Verified synthetic source table: {source_table}")
source.orderBy("user_id").show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC ```text
# MAGIC Project/branch: <project>/production (example only; in Free Edition create the single project
# MAGIC once if the successful project list is empty; in shared workspaces use an assigned project).
# MAGIC Synced table: skipped in this example. Record the reason if Lakebase or the sync is unavailable.
# MAGIC Data rule: a UC synced snapshot is an app-facing copy; operational Postgres records
# MAGIC remain in Postgres when Postgres is the system of record.
# MAGIC ```
# MAGIC
# MAGIC If authorized, Catalog Explorer → source table → **Create** → **Synced table**. Choose
# MAGIC destination catalog/schema and enter a destination table name; select Lakebase Postgres
# MAGIC Autoscaling, project, branch and database. Snapshot is under **On-demand** → **Advanced
# MAGIC settings**. The initial load begins at creation; later snapshots are manual or scheduled.
# MAGIC Review settings before confirming. In Lakebase SQL Editor, inspect
# MAGIC the actual destination and sample rows. Clean up only resources created for this exercise
# MAGIC and only when your workspace instructions permit it.
