# Databricks notebook source
# Assignment 11 — Lakebase (managed Postgres OLTP).
# Creates only the synthetic Unity Catalog source table, which the later topics reuse. Reuse or create the one
# Free Edition project when appropriate; shared-workspace projects must be assigned.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 11 — Lakebase
# MAGIC
# MAGIC Create a three-row Unity Catalog source table, copy it into Lakebase with a synced table, and read the copy
# MAGIC from Postgres.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Required: your topic 02 catalog and scratch schema, `USE_SCHEMA` and `CREATE_TABLE` on the schema that will
# MAGIC hold the synced table, and the `databricks` CLI with the course profile.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — List the Lakebase projects
# MAGIC
# MAGIC 1. In a local terminal that uses the course profile, run the command below.
# MAGIC 2. Note which outcome you get: projects, an empty list, or an error. Step 2 says what each one allows.
# MAGIC
# MAGIC ```bash
# MAGIC databricks postgres list-projects
# MAGIC ```

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Decide which project you may use
# MAGIC
# MAGIC 1. Free Edition, a project is listed: reuse it, create nothing.
# MAGIC 2. Free Edition, empty list after a successful command: create the account's single project in Step 3, and
# MAGIC    only in this case.
# MAGIC 3. Shared workspace: only the project assigned by the instructor or administrator; create none without
# MAGIC    their explicit authorization.
# MAGIC 4. Command failed, feature missing or access denied: not an empty list, so do not try to create a project.
# MAGIC 5. No usable project? Skip the Lakebase steps, do only the Unity Catalog ones, and record why.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — Create the project (Free Edition, empty list only)
# MAGIC
# MAGIC UI walkthrough: LESSON.md, section "Choose a Lakebase project".
# MAGIC
# MAGIC 1. App switcher, upper-right corner → **Lakebase App** → **New project**.
# MAGIC 2. **Display name**: `Lakebase Course`. Note the exact project ID after checking the derived resource name
# MAGIC    (such as `projects/lakebase-course`).
# MAGIC 3. Postgres version: keep the suggested one unless your instructor tells you otherwise. Region: the workspace's.
# MAGIC 4. Start the creation and wait until the project is ready.
# MAGIC 5. Run `databricks postgres list-projects` again and find the project.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Alternative: create the project with the CLI
# MAGIC
# MAGIC Alternative to Step 3, from the repository root in PowerShell. Skip it when a project is already listed.
# MAGIC
# MAGIC ```powershell
# MAGIC databricks postgres create-project lakebase-course --json '@course/11-lakebase/project-request.json'
# MAGIC ```
# MAGIC
# MAGIC The JSON file gives the project the display name `Lakebase Course`; `lakebase-course` is the project ID.
# MAGIC When creation has finished, run `databricks postgres list-projects` again and check that the project appears.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — List the branches of your project
# MAGIC
# MAGIC 1. Run this only for a project that `databricks postgres list-projects` listed. Replace `<PROJECT_ID>` with
# MAGIC    its actual ID and remove the brackets.
# MAGIC
# MAGIC ```bash
# MAGIC databricks postgres list-branches projects/<PROJECT_ID>
# MAGIC ```
# MAGIC
# MAGIC 2. Note the branch to use everywhere: `production` for a new project; in a shared workspace, the branch the
# MAGIC    instructor assigned.
# MAGIC 3. Keep actual project IDs out of saved notes: write `<project>` and `<branch>` there instead.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Set the notebook inputs
# MAGIC
# MAGIC 1. Run the first cell: it creates the six widgets.
# MAGIC 2. In the widget panel, type your topic 02 `catalog` and `schema`, then run the second cell: no output means
# MAGIC    valid values.
# MAGIC 3. Leave `destination_catalog` and `destination_schema` blank unless another destination was assigned: blank
# MAGIC    reuses the source values. Was one assigned? Type its exact values here and in the Step 9 dialog.
# MAGIC 4. Keep `destination_table` at `lakebase_source_synced`.
# MAGIC 5. `lakebase_database`: `databricks_postgres` on a new project, otherwise the database given for the
# MAGIC    existing one.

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
# DBTITLE 1,Read and validate the widget values
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
# A blank destination catalog or schema falls back to the source catalog or schema.
destination_catalog = dbutils.widgets.get("destination_catalog").strip() or catalog
destination_schema = dbutils.widgets.get("destination_schema").strip() or schema
destination_table = dbutils.widgets.get("destination_table").strip()
lakebase_database = dbutils.widgets.get("lakebase_database").strip()

import re

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# Catalog, schema and table names must be simple identifiers, for example without dots or spaces.
if any(
    not _IDENTIFIER.fullmatch(value)
    for value in (catalog, schema, destination_catalog, destination_schema, destination_table)
):
    raise ValueError("Set catalog/schema from topic 02 and simple destination catalog, schema, and table identifiers.")
if not lakebase_database:
    raise ValueError("Set lakebase_database to the database selected for the project.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 7 — Create the source table
# MAGIC
# MAGIC 1. Run the cell below: it creates `<catalog>.<schema>.lakebase_source` with three synthetic rows, or checks
# MAGIC    an existing copy. The sync is created later by hand (Step 9).
# MAGIC 2. No error and the `Verified source Unity Catalog table:` line mean exactly those three rows.
# MAGIC 3. Note the other printed lines: destination Unity Catalog table, Lakebase Postgres database, Postgres
# MAGIC    table, sync mode and key. Enter these names in the UI steps.
# MAGIC 4. A `ValueError` means the table holds different rows or another schema: use a personal lab schema without
# MAGIC    that table.

# COMMAND ----------
# DBTITLE 1,Exercise 1 — create the UC table a synced table would copy
# A synced table copies this UC source into Postgres and creates a Unity
# Catalog synced object using the destination name selected in the UI.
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

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 8 — Inspect the source table
# MAGIC
# MAGIC 1. Run the cell below: `DESCRIBE TABLE` lists the columns of the source table.
# MAGIC 2. Confirm `user_id`, `segment`, `engagement_score` and `last_seen_date`.
# MAGIC 3. Check the key before the sync: `user_id` is unique and non-null here, one row per user. Select it as the
# MAGIC    primary key in Step 10.

# COMMAND ----------
# DBTITLE 1,Inspect the source table (what the synced copy would reflect)
spark.sql(f"DESCRIBE TABLE {source_table}").show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 9 — Create the synced table: destination name
# MAGIC
# MAGIC Not authorized to create the sync? Record why under Deliverable.
# MAGIC
# MAGIC 1. In Catalog Explorer, **Create** → **Synced table** on the source table `<catalog>.<schema>.lakebase_source`
# MAGIC    opens the dialog.
# MAGIC 2. **Destination → Name**: table = the `destination_table` widget value (`lakebase_source_synced` unless
# MAGIC    changed); catalog and schema = the destination ones printed by the notebook. This becomes the Unity
# MAGIC    Catalog name of the synced table.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 10 — Create the synced table: target, sync mode and key
# MAGIC
# MAGIC 1. **Lakebase Postgres Database**: your project (Steps 1 to 4). Branch: `production`, or the assigned branch.
# MAGIC    Database: `databricks_postgres`, or the assigned database. The copy is the Postgres table printed by the
# MAGIC    notebook.
# MAGIC 2. **Synchronization settings**: pick **On-demand**. Then expand **Advanced settings** and pick **Snapshot**.
# MAGIC 3. **Pipeline settings**: **Create new**.
# MAGIC 4. **Schema**: primary key `user_id`, with **Unique** selected. No timeseries key.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 11 — Create the synced table: review, create, wait
# MAGIC
# MAGIC 1. Before you click **Create**, compare project, branch, database, sync mode, primary key, source table,
# MAGIC    destination catalog, schema and table with the printed names.
# MAGIC 2. Click **Create** only when the assignment authorizes it (Step 9). The first snapshot starts at creation.
# MAGIC 3. Catalog Explorer → the synced table → **Overview**: wait until the initial sync completes. Watch the sync
# MAGIC    and pipeline status, and record the last completed update.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 12 — Read the copy from Postgres
# MAGIC
# MAGIC Only after the initial sync completed.
# MAGIC
# MAGIC 1. In the **Lakebase App** (app switcher), open SQL Editor for the project, branch and database used in the
# MAGIC    dialog.
# MAGIC 2. Run this query read-only. For both placeholders use the schema and table of the dialog; the double quotes
# MAGIC    around the schema name stay.
# MAGIC
# MAGIC ```sql
# MAGIC SELECT user_id, segment, engagement_score, last_seen_date
# MAGIC FROM "<destination_schema>"."<destination_table>"
# MAGIC ORDER BY user_id;
# MAGIC ```
# MAGIC
# MAGIC 3. Expect the three source rows. A matching count is not enough: compare `segment` and `engagement_score`
# MAGIC    for each `user_id`.
# MAGIC 4. The copy is managed: never write to it from Postgres.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 13 — Optional: register the database in Unity Catalog
# MAGIC
# MAGIC 1. Catalog Explorer → **Create a catalog**.
# MAGIC 2. Name: for example `lakebase_catalog`. Type: **Lakebase Postgres**. Then pick the project, branch and
# MAGIC    database.
# MAGIC 3. It is not the catalog and schema that hold the synced table.
# MAGIC 4. It needs metastore `CREATE CATALOG`. To browse or query the read-only catalog you need serverless SQL
# MAGIC    warehouse or serverless notebook/job compute; Pro and classic compute cannot be used.
# MAGIC 5. Option or permission missing: write it down as a limitation.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 14 — Write where each kind of table belongs
# MAGIC
# MAGIC One paragraph for a real system: which tables would you serve as synced read-only snapshots, and which would
# MAGIC stay in Postgres as the source of truth?
# MAGIC
# MAGIC **Your answer:**

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a Markdown cell below and record:
# MAGIC
# MAGIC - Project path: reused, created or assigned project, or Lakebase unavailable.
# MAGIC - Redacted `<project>`, `<branch>`, database, source table, synced Unity Catalog table, Postgres table, sync
# MAGIC   mode and primary key. Sync skipped: these are the planned values; write why and the first unavailable step.
# MAGIC   Never invent a project, branch or synced table.
# MAGIC - Whether the initial Snapshot completed, and whether the Postgres rows matched the source by `user_id`.
# MAGIC
# MAGIC Saved notes: placeholders only.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Only the synthetic source table was created by this notebook. Keep the Lakebase project, branch and database.
# MAGIC With authorization, remove only the sync you created for this assignment, after saving the evidence and
# MAGIC checking that nothing depends on it. Drop the source table only after the labs that depend on it are done.
