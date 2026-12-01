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
# MAGIC Lakebase is managed Postgres for apps and agents; Unity Catalog is our
# MAGIC lakehouse. A synced table copies a Unity Catalog source into Postgres and
# MAGIC creates a corresponding synced object in Unity Catalog.
# MAGIC
# MAGIC Source: `<catalog>.<schema>.lakebase_source`
# MAGIC Synced Unity Catalog table: `<destination_catalog>.<destination_schema>.<destination_table>`
# MAGIC Postgres table: `<destination_schema>.<destination_table>` in `<lakebase_database>`
# MAGIC This notebook creates only the synthetic source table, not Lakebase resources.
# MAGIC
# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Explain which data belongs in an operational Postgres database and which data is served there as a managed copy.
# MAGIC - Trace the source, sync pipeline, Unity Catalog destination and Postgres destination.
# MAGIC - Choose a sync mode, verify the loaded rows, and diagnose access or freshness issues.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Start with your topic 02 scratch catalog and schema. In the local terminal use the course CLI profile to list Lakebase projects. Reuse an existing Free Edition project or the project assigned in a shared workspace. Treat a denied command or missing feature as a limitation and complete the source-only path if necessary.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Follow the data through both namespaces
# MAGIC
# MAGIC The lab starts with three synthetic profiles in a managed Unity Catalog source table. A Lakebase sync creates a managed copy that an application can query from Postgres. Unity Catalog exposes a synced table that references the sync pipeline. Identify that catalog object and the physical Postgres destination independently when troubleshooting.
# MAGIC
# MAGIC | Location | Role | Assignment value |
# MAGIC |---|---|---|
# MAGIC | Unity Catalog source | Authoritative profile rows for the exercise | `<catalog>.<schema>.lakebase_source` |
# MAGIC | Unity Catalog synced table | Catalog object associated with the sync | `<destination_catalog>.<destination_schema>.lakebase_source_synced` by default |
# MAGIC | Lakebase target | Database selected within a project and branch | `databricks_postgres` by default on a new project |
# MAGIC | Postgres table | Application read destination inside the chosen database | `<destination_schema>.lakebase_source_synced` by default |
# MAGIC
# MAGIC When destination catalog and schema are blank, the notebook uses the entered source values. If an instructor assigns a different destination, keep the widget values and UI destination in sync. The destination catalog is part of the Unity Catalog name. The destination schema and table names identify the Postgres object once you have connected to the correct branch and database.
# MAGIC
# MAGIC An app could use the synced profile table to display a user's segment and score. Store an app-owned preference or a user's latest interaction in a separate operational table with its own owner and update policy. Use read queries for the synced table and propose changes to the profiles upstream in Unity Catalog. Registering a Postgres database as a catalog is a separate direction of access that lets supported Databricks compute query it. [Synced tables](https://docs.databricks.com/aws/en/oltp/projects/sync-tables)

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Choose a key and refresh cadence
# MAGIC
# MAGIC One current profile per user makes `user_id` an appropriate unique key. Before creating a sync, check the source preview for nulls and duplicates. A real feed with more than one observation per user needs an explicit rule for choosing the current record or a different key. Using a primary key tells the copy how to identify a row. It does not choose which source values should represent the latest business state.
# MAGIC
# MAGIC | Sync mode | Data movement | When to consider it |
# MAGIC |---|---|---|
# MAGIC | Snapshot | Copies the full source each time it runs | A small table and a refresh that can be initiated after reviewing the data. |
# MAGIC | Triggered | Applies source changes when a refresh runs, with a supported change feed | Updates made in batches on a known cadence. |
# MAGIC | Continuous | Applies source changes on an ongoing basis, with a supported change feed | An application with a stricter freshness requirement. |
# MAGIC
# MAGIC Choose **On-demand → Snapshot** for the three synthetic rows. The initial copy runs after creation. Later runs require a trigger, such as **Sync now** or a configured job. An updated source does not establish that the current copy reflects it. Record the last completed update and check its result against the expected source version. For a production reader, decide whether it can show an older value when its freshness target is missed.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Verify each stage before connecting a consumer
# MAGIC
# MAGIC Start by reviewing the notebook's source name, columns, key uniqueness and row count. Next, inspect the synced table's **Overview** and confirm the pipeline completed its initial snapshot. Finally, select the same project, branch and database in Lakebase before running the read-only verification query. Compare rows by `user_id` and inspect values such as `segment` and `engagement_score`. A count alone can miss rows copied from a different branch or earlier snapshot.
# MAGIC
# MAGIC Distinguish a missing object from missing access. A successful project list with zero results is different from a failed list call. A Lakebase SQL connection can also succeed while a query fails to resolve a table, for instance if the branch or schema differs from the intended target. A pending pipeline run and a denied Postgres read should be recorded as separate observations.
# MAGIC
# MAGIC For a service deployment, record its read identity, connection target, required freshness and expected behavior if the copy becomes unavailable. Confirm the application connects to an approved dev branch for the initial test. Verify a known key against the completed sync before directing consumers to the approved target. If the lab can only create the Unity Catalog source, document which later stage could not be exercised.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. In your local terminal, list projects with `databricks postgres list-projects`. Select the assigned or existing project and inspect branches with `databricks postgres list-branches projects/<PROJECT_ID>`. Follow the lesson's new-project path only when applicable.
# MAGIC 2. Run the notebook setup with your source `catalog` and `schema`. Review the printed destination catalog, schema, table and database. Verify that the source has three distinct non-null `user_id` values.
# MAGIC 3. If authorized, in **Catalog → source table → Create → Synced table**, enter the printed Unity Catalog destination and select the intended Lakebase project, branch and database. Choose **On-demand → Snapshot** and the unique `user_id` key.
# MAGIC 4. Wait for the initial sync in **Overview**. In the Lakebase SQL Editor choose that same project, branch and database and run the read query in the detailed exercise cell.
# MAGIC 5. Record whether the Postgres result matched the source, including the snapshot outcome. If Lakebase is unavailable, record the missing stage and describe the planned destination.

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

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if any(
    not _IDENTIFIER.fullmatch(value)
    for value in (catalog, schema, destination_catalog, destination_schema, destination_table)
):
    raise ValueError(
        "Set catalog/schema from topic 02 and simple destination catalog, schema, and table identifiers."
    )
if not lakebase_database:
    raise ValueError("Set lakebase_database to the database selected for the project.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Lesson recap
# MAGIC
# MAGIC | Concept | What it is |
# MAGIC |---|---|
# MAGIC | Project | Container for Postgres databases and branches; Free Edition allows one per account |
# MAGIC | Branch | Isolated copy — `production` by default; feature branches for dev work |
# MAGIC | Source UC table | `<catalog>.<schema>.lakebase_source` |
# MAGIC | Synced UC table | `<destination_catalog>.<destination_schema>.<destination_table>` |
# MAGIC | Postgres table | `<destination_schema>.<destination_table>` in `<lakebase_database>` |
# MAGIC | Snapshot key | `user_id`; unique and non-null in this synthetic source |
# MAGIC | Registered catalog | Optional read-only view of a Lakebase database in Unity Catalog |
# MAGIC
# MAGIC CLI: `databricks postgres list-projects`, then `databricks postgres list-branches projects/<PROJECT_ID>` · UI: app switcher → Lakebase App → project → branch → database
# MAGIC
# COMMAND ----------
# DBTITLE 1,Exercise 1 — list Lakebase projects from your terminal
# MAGIC %md
# MAGIC In an authenticated terminal, run `databricks postgres list-projects`.
# MAGIC - Free Edition: reuse the one listed project. If the command succeeds with an empty list,
# MAGIC   create the account's single project. In the UI, open the app switcher → **Lakebase App** →
# MAGIC   **New project**. Set **Display name** to `Lakebase Course` and verify the generated resource
# MAGIC   name shown in the dialog (for example, `projects/lakebase-course`). Keep the suggested
# MAGIC   Postgres version; the region is set by the workspace. A new project has a `production` branch
# MAGIC   and a `databricks_postgres` database. Use its actual project ID from the UI/list-projects.
# MAGIC   Alternatively, from the repository root,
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

# COMMAND ----------
# DBTITLE 1,Inspect the source table (what the synced copy would reflect)
spark.sql(f"DESCRIBE TABLE {source_table}").show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Create and verify the synced table (only if authorized)
# MAGIC
# MAGIC 1. In Catalog Explorer, open the source Unity Catalog table printed above and choose
# MAGIC    **Create** → **Synced table**.
# MAGIC 2. Under **Destination → Name**, use the printed destination catalog and schema. The
# MAGIC    `destination_table` widget defaults to `lakebase_source_synced`. Enter its current value;
# MAGIC    this creates `<destination_catalog>.<destination_schema>.<destination_table>`.
# MAGIC 3. Select the project listed earlier, its `production` branch (or the assigned branch), and
# MAGIC    the database printed above. A new project uses `databricks_postgres` by default.
# MAGIC 4. Under **Synchronization settings**, choose **On-demand** → **Advanced settings** →
# MAGIC    **Snapshot**. Under **Pipeline settings**, choose **Create new**. Under **Schema**, verify
# MAGIC    `user_id` as the primary key and keep **Unique** selected.
# MAGIC 5. Review source table, destination catalog/schema/table, project, branch, database, sync mode,
# MAGIC    and primary key. Click **Create** only when the workspace assignment authorizes the sync.
# MAGIC    The initial snapshot starts at creation. Check **Overview** in Catalog Explorer and wait
# MAGIC    for the initial sync to complete.
# MAGIC 6. In the Lakebase App, select the same project, branch, and database. In SQL Editor run this
# MAGIC    read-only query, replacing both placeholders with the chosen schema and table:
# MAGIC
# MAGIC    ```sql
# MAGIC    SELECT user_id, segment, engagement_score, last_seen_date
# MAGIC    FROM "<destination_schema>"."<destination_table>"
# MAGIC    ORDER BY user_id;
# MAGIC    ```
# MAGIC
# MAGIC    Expect the same three rows as the source. Do not write to the synced Postgres table.
# MAGIC
# MAGIC ## Optional: register the database in Unity Catalog
# MAGIC
# MAGIC In Catalog Explorer, choose **Create a catalog**, enter a name such as `lakebase_catalog`,
# MAGIC select **Lakebase Postgres** as the catalog type, then choose the project, branch, and database.
# MAGIC This is separate from the synced-table destination. It requires metastore `CREATE CATALOG`;
# MAGIC browsing and querying the read-only catalog requires serverless SQL warehouse or serverless
# MAGIC notebook/job compute. Pro/classic compute is unsupported.
# MAGIC

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Check the fully qualified source and synced Unity Catalog names against the selected branch, database, and Postgres schema/table. Confirm all three `user_id` records after a completed Snapshot or record the first unavailable step.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Record the applicable project path and redacted project, branch, database, source table, synced
# MAGIC Unity Catalog table, Postgres table, sync mode, and primary key—or why you skipped the sync.
# MAGIC Keep actual IDs and workspace-specific object names in the workspace only. Add one paragraph
# MAGIC distinguishing synced read-only snapshots from operational Postgres tables that remain the
# MAGIC source of truth.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the project, branch and database. After saving your evidence, remove your assignment sync only if it was created for this exercise and has no other consumers. Drop only the synthetic Unity Catalog source when it is safe to remove.
