# Databricks notebook source
# Assignment 11 - Lakebase (managed Postgres OLTP).
# Creates only a synthetic Unity Catalog source table. Reuse or create the one
# Free Edition project when appropriate; shared-workspace projects must be assigned.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 11 — Lakebase
# MAGIC
# MAGIC **Goal**: see where Lakebase sits in the stack and prepare its data path.
# MAGIC
# MAGIC Lakebase = fully managed Postgres for apps/agents; Unity Catalog = our
# MAGIC lakehouse. The bridge between them: **synced tables** (UC → Postgres, managed read-only)
# MAGIC and registered databases may expose Postgres data to Unity Catalog where
# MAGIC that feature is available. Confirm behavior in your workspace UI.
# MAGIC
# COMMAND ----------
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()

import re

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not _IDENTIFIER.fullmatch(catalog) or not _IDENTIFIER.fullmatch(schema):
    raise ValueError("Set catalog and schema widgets to simple Unity Catalog identifiers before running write cells.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Lesson recap
# MAGIC
# MAGIC | Concept | What it is |
# MAGIC |---|---|
# MAGIC | Project | Container for Postgres databases and branches; Free Edition allows one per account |
# MAGIC | Branch | Isolated copy — `production` by default; feature branches for dev work |
# MAGIC | Synced table | Unity Catalog table copied into Postgres (destination name is selected during creation) |
# MAGIC | Registered catalog | Lakebase database visible as a read-only catalog in Unity Catalog |
# MAGIC
# MAGIC CLI: `databricks postgres list-projects`, then `databricks postgres list-branches projects/<PROJECT_ID>` · UI: app switcher → Lakebase Postgres → Autoscaling
# MAGIC
# COMMAND ----------
# DBTITLE 1,Exercise 1 — list Lakebase projects from your terminal
# MAGIC %md
# MAGIC In an authenticated terminal, run `databricks postgres list-projects`.
# MAGIC - Free Edition: reuse the one listed project. If the command succeeds with an empty list,
# MAGIC   create the account's single project. UI path: workspace app switcher (upper-right) →
# MAGIC   **Lakebase Postgres** → **New project**. For **Project name**, enter `lakebase-course`:
# MAGIC   start with a lowercase letter and use only lowercase letters, numbers, and hyphens. If there
# MAGIC   is a separate **Display name** field, it can contain a friendly name such as `Lakebase Course`.
# MAGIC   Keep the suggested Postgres version and click **Create project**; the region is assigned from
# MAGIC   the workspace. The project starts with a `production` branch and `databricks_postgres` database.
# MAGIC   Use its actual project ID from the UI/list-projects. Alternatively, from the repository root,
# MAGIC   run `databricks postgres create-project lakebase-course --json '@course/11-lakebase/project-request.json'`.
# MAGIC - Shared course workspace: use only the project assigned by the instructor/admin; do not
# MAGIC   create one unless authorized.
# MAGIC - If the command errors, access is denied, or Lakebase is unavailable, do not treat that as
# MAGIC   an empty list or try to create a project. Record the limitation and continue with the UC table.
# MAGIC
# MAGIC For the selected project, run `databricks postgres list-branches projects/<PROJECT_ID>`.
# MAGIC Replace the placeholder with an ID from the successful project list. Keep real names and IDs
# MAGIC out of saved notes.


# COMMAND ----------
# DBTITLE 1,Exercise 2 — create the UC table a synced table would copy
# A synced table copies a UC table (main.default.x) into Postgres under the
# destination table name selected in the create-synced-table flow.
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

# COMMAND ----------
# DBTITLE 1,Inspect the source table (what the synced copy would reflect)
spark.sql(f"DESCRIBE TABLE {source_table}").show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC In the workspace UI:
# MAGIC
# MAGIC 1. Catalog → `lakebase_source` → **Create** → **Synced table**. Choose the destination
# MAGIC    catalog/schema and enter the destination table name. Select Lakebase Postgres
# MAGIC    **Autoscaling**, project, branch and database. For a snapshot, choose **On-demand**,
# MAGIC    then **Advanced settings** → **Snapshot**. Snapshot and Triggered are both On-demand
# MAGIC    modes. The initial load starts at creation; later Snapshot syncs are manual or scheduled.
# MAGIC    Review all settings and create only when authorized. The table name is configurable.
# MAGIC 2. (Optional, permission-dependent) Catalog Explorer → **Create a catalog** → **Lakebase
# MAGIC    Postgres** → **Autoscaling**; select project, branch and database. This requires
# MAGIC    metastore `CREATE CATALOG`. Browse/query the read-only registered catalog with serverless
# MAGIC    SQL warehouse or serverless notebook/job compute; Pro/classic compute is unsupported.
# MAGIC
# MAGIC Record the applicable project path (existing/new Free Edition project, assigned shared project,
# MAGIC or unavailable), redacted `<project>`, `<branch>`, and `<synced-table>` references, or explain
# MAGIC why Lakebase/sync work was skipped.
# MAGIC Then one paragraph: which tables would become synced snapshots (read-only, app-facing)
# MAGIC vs. which would stay in Postgres as the operational source of truth?
