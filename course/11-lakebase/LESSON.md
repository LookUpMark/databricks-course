# Assignment 11 — Lakebase

Worked example: [solution notebook](solution.py).

## Learning goals

- Explain which data belongs in an operational Postgres database and which data is served there as a managed copy.
- Trace the source, sync pipeline, Unity Catalog destination and Postgres destination.
- Choose a sync mode, verify the loaded rows, and diagnose access or freshness issues.

## Before you start

Open the [assignment notebook](databricks_notebook_source.py). Set its `catalog` and `schema` widgets to the assigned catalog and personal scratch schema you used in [topic 02](../02-unity-catalog/LESSON.md). The source table created by the notebook is:

`<catalog>.<schema>.lakebase_source`

The default sync target is in the same Unity Catalog catalog and schema:

- Synced Unity Catalog table: `<destination_catalog>.<destination_schema>.<destination_table>` (table widget default: `lakebase_source_synced`)
- Lakebase Postgres database: `databricks_postgres` (the default database in a new project; choose the actual assigned database for an existing project)
- Postgres table: `<destination_schema>.<destination_table>` inside that database
- Primary key: `user_id` (unique and non-null in the synthetic source)
- Sync mode: On-demand → Snapshot

The notebook's destination catalog and schema widgets default to the source catalog and schema when left blank. Its destination table defaults to `lakebase_source_synced`, and its database defaults to `databricks_postgres`. If you use a different authorized destination, set the widgets to those exact values and enter the same values in the UI. You need `USE_SCHEMA` and `CREATE_TABLE` on the Unity Catalog schema where the synced table will be created. The notebook creates only the synthetic source table; it does not create a Lakebase project or synced table.

## 1. Choose a Lakebase project

Start with `databricks postgres list-projects` using the course profile. A new Free Edition account might not have a project yet; Free Edition allows one Lakebase project per account ([current limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)).

A project is a container for Postgres databases and branches. A branch is an isolated copy; the default one is `production`, and feature branches serve dev work.

Each branch runs on its own compute, sized in compute units: an autoscaling compute ranges from 0.5 to 64 CU, and scale to zero can suspend an idle compute to avoid cost. The inactivity timeout defaults to 24 hours and is configurable, so the first connection after idle time waits while the compute resumes. See [manage computes](https://docs.databricks.com/aws/en/oltp/projects/manage-computes) and [scale to zero](https://docs.databricks.com/aws/en/oltp/projects/scale-to-zero).

- **Free Edition, one project listed:** reuse that project. Do not create another.
- **Free Edition, no projects listed:** only when `list-projects` succeeds and returns no projects, create the account's single project.

  **Create it in the UI:**

  1. Open the app switcher in the upper-right corner and select the **Lakebase App**.
  2. Click **New project**.
  3. Set **Display name** to `Lakebase Course`. The UI derives a resource name such as `projects/lakebase-course`; verify and record the exact project ID shown.
  4. Keep the suggested Postgres version unless the instructor says otherwise. The project uses the workspace region.
  5. Create the project and wait for it to finish. A new project has a `production` branch and a `databricks_postgres` database.
  6. Confirm the project appears in the list. Use its actual project ID for the branch command below.

  For the current UI walkthrough, see [Manage projects](https://docs.databricks.com/aws/en/oltp/projects/manage-projects).

  **Or create it with the CLI from the repository root (PowerShell):**

  ```powershell
  databricks postgres create-project lakebase-course --json '@course/11-lakebase/project-request.json'
  ```

  Here `lakebase-course` is the project ID and the JSON file sets the display name to `Lakebase Course`. Wait for creation to finish, then run `databricks postgres list-projects` again. Do not run the CLI create command if a project is already listed.

- **Instructor-managed or other shared workspace:** use only the project assigned by the instructor or administrator. Do not create a project in a shared workspace unless they explicitly authorize it. If none is assigned, skip the Lakebase operations and complete the Unity Catalog exercise.
- **Command error, missing feature, or permission denied:** this is not an empty project list. Do not attempt project creation; record that Lakebase is unavailable or access is missing, then complete the Unity Catalog exercise.

## 2. Follow the data through both namespaces

Lakebase is managed Postgres for apps and agents; the Unity Catalog tables hold the lakehouse data.

The lab starts with three synthetic profiles in a managed Unity Catalog source table. A Lakebase sync creates a managed copy that an application can query from Postgres. Unity Catalog exposes a synced table that references the sync pipeline. Identify that catalog object and the physical Postgres destination independently when troubleshooting.

| Location | Role | Assignment value |
|---|---|---|
| Unity Catalog source | Authoritative profile rows for the exercise | `<catalog>.<schema>.lakebase_source` |
| Unity Catalog synced table | Catalog object associated with the sync | `<destination_catalog>.<destination_schema>.lakebase_source_synced` by default |
| Lakebase target | Database selected within a project and branch | `databricks_postgres` by default on a new project |
| Postgres table | Application read destination inside the chosen database | `<destination_schema>.lakebase_source_synced` by default |

When destination catalog and schema are blank, the notebook uses the entered source values. If an instructor assigns a different destination, keep the widget values and UI destination in sync. The destination catalog is part of the Unity Catalog name. The destination schema and table names identify the Postgres object once you have connected to the correct branch and database.

An app could use the synced profile table to display a user's segment and score. Store an app-owned preference or a user's latest interaction in a separate operational table with its own owner and update policy. Use read queries for the synced table and propose changes to the profiles upstream in Unity Catalog. Registering a Postgres database as a catalog is a separate direction of access that lets supported Databricks compute query it. [Synced tables](https://docs.databricks.com/aws/en/oltp/projects/sync-tables)

Further viewing: a [Lakebase tutorial](https://www.youtube.com/watch?v=tI1j97-OIS0) explains the project, branch, compute, and scale-to-zero model, then walks a prerequisite checklist before syncing — a primary key on the source, a change feed for the incremental modes, and hourly OAuth tokens — including the reverse direction that captures Postgres changes back into Delta tables where that capability is enabled.

## 3. Choose a key and refresh cadence

One current profile per user makes `user_id` an appropriate unique key. Before creating a sync, check the source preview for nulls and duplicates. A real feed with more than one observation per user needs an explicit rule for choosing the current record or a different key. Using a primary key tells the copy how to identify a row. It does not choose which source values should represent the latest business state.

| Sync mode | Data movement | When to consider it |
|---|---|---|
| Snapshot | Copies the full source each time it runs | A small table and a refresh that can be initiated after reviewing the data. |
| Triggered | Applies source changes when a refresh runs, with a supported change feed | Updates made in batches on a known cadence. |
| Continuous | Applies source changes on an ongoing basis, with a supported change feed | An application with a stricter freshness requirement. |

Choose **On-demand → Snapshot** for the three synthetic rows. The initial copy runs after creation. Later runs require a trigger, such as **Sync now** or a configured job. An updated source does not establish that the current copy reflects it. Record the last completed update and check its result against the expected source version. For a production reader, decide whether it can show an older value when its freshness target is missed.

## 4. Verify each stage before connecting a consumer

Start by reviewing the notebook's source name, columns, key uniqueness and row count. Next, inspect the synced table's **Overview** and confirm the pipeline completed its initial snapshot. Finally, select the same project, branch and database in Lakebase before running the read-only verification query. Compare rows by `user_id` and inspect values such as `segment` and `engagement_score`. A count alone can miss rows copied from a different branch or earlier snapshot.

Distinguish a missing object from missing access. A successful project list with zero results is different from a failed list call. A Lakebase SQL connection can also succeed while a query fails to resolve a table, for instance if the branch or schema differs from the intended target. A pending pipeline run and a denied Postgres read should be recorded as separate observations.

For a service deployment, record its read identity, connection target, required freshness and expected behavior if the copy becomes unavailable. Confirm the application connects to an approved dev branch for the initial test. Verify a known key against the completed sync before directing consumers to the approved target. If the lab can only create the Unity Catalog source, document which later stage could not be exercised.

Connections authenticate with a Databricks identity rather than a fixed Postgres password: applications present a short-lived OAuth token as the password, refreshed on an hourly cycle, so a long-running reader must fetch a fresh token on reconnect. Native Postgres password authentication exists, and the docs flag it for applications that cannot refresh credentials hourly. See [Lakebase authentication](https://docs.databricks.com/aws/en/oltp/projects/authentication).

## 5. Guided walkthrough

1. For the selected project, copy its actual project ID into `databricks postgres list-branches projects/<PROJECT_ID>`, replacing `<PROJECT_ID>` and removing the brackets. Run the branch command only for a project that was listed. A new project has the `production` branch; use the branch assigned by the instructor in a shared workspace. Keep actual project IDs out of saved notes.

2. Run the notebook setup and source-table cells. Set `catalog` and `schema` to your topic 02 values. Unless you have been assigned another destination namespace, leave `destination_catalog` and `destination_schema` blank so they reuse those values. Keep `destination_table` as `lakebase_source_synced` and `lakebase_database` as `databricks_postgres` for a new project. The notebook prints the exact source and destination names. Confirm that `<catalog>.<schema>.lakebase_source` contains the three synthetic rows and columns `user_id`, `segment`, `engagement_score`, and `last_seen_date`.

3. In Catalog Explorer, open the source table `<catalog>.<schema>.lakebase_source` and choose **Create** → **Synced table**. Configure the dialog:

   - **Destination → Name:** use the printed destination catalog and schema; enter the current `destination_table` value (default `lakebase_source_synced`). This creates the Unity Catalog synced table `<destination_catalog>.<destination_schema>.<destination_table>`.
   - **Lakebase Postgres Database:** select the project from step 1, its `production` branch (or assigned branch), and `databricks_postgres` (or the actual database assigned to you). The resulting Postgres table is `<destination_schema>.<destination_table>` inside the selected database.
   - **Synchronization settings:** select **On-demand**, expand **Advanced settings**, and choose **Snapshot**.
   - **Pipeline settings:** choose **Create new** for this exercise.
   - **Schema:** verify `user_id` as the primary key and keep it **Unique**. The sample has one non-null row per `user_id`, so no timeseries key is needed.

   Review the source table, destination catalog/schema/table, project, branch, database, sync mode, and primary key before clicking **Create**. Create the sync only if the workspace assignment authorizes it. The initial snapshot starts at creation. Later Snapshot refreshes must be run manually with **Sync now** or scheduled through a Lakeflow Jobs Database Table Sync pipeline task.

4. After creation, open the synced table in Catalog Explorer and check its **Overview** for sync and pipeline status. Wait for the initial sync to complete.

5. In the Lakebase App, select the same project, branch, and database, then open SQL Editor. Query the Postgres destination table read-only:

   ```sql
   SELECT user_id, segment, engagement_score, last_seen_date
   FROM "<destination_schema>"."<destination_table>"
   ORDER BY user_id;
   ```

   Replace both placeholders with the schema and table selected in the synced-table dialog. Keep the double quotes around the schema name. Expect the same three rows as the Unity Catalog source. Synced tables are managed copies; do not write to them from Postgres.

6. **Optional: register the Lakebase database in Unity Catalog.** In Catalog Explorer, choose **Create a catalog**, enter a catalog name such as `lakebase_catalog`, select **Lakebase Postgres** as the catalog type, then choose the project, branch, and database. This is separate from the destination catalog/schema used for the synced table. Registration requires metastore `CREATE CATALOG`; browsing and querying the resulting read-only catalog requires serverless SQL warehouse or serverless notebook/job compute. Pro and classic compute are unsupported. If this option or permission is unavailable, record that limitation.

## Check your work

The synthetic source is `<catalog>.<schema>.lakebase_source`. If you created the sync, its Unity Catalog name is `<destination_catalog>.<destination_schema>.<destination_table>`, and its Postgres table is `<destination_schema>.<destination_table>` in the selected database. Confirm the `user_id` primary key is unique, the initial Snapshot completed, and the Postgres query returns the three source rows. Otherwise record why the sync was skipped.

Check the fully qualified source and synced Unity Catalog names against the selected branch, database, and Postgres schema/table. Confirm all three `user_id` records after a completed Snapshot or record the first unavailable step.

## Deliverable

Record the applicable project path (existing Free Edition project, newly created Free Edition project, assigned shared-workspace project, or Lakebase unavailable), redacted `<project>`, `<branch>`, database, source table, synced Unity Catalog table, Postgres table, sync mode, and primary key—or why the sync was skipped. Use placeholders in saved notes; keep actual project IDs and workspace-specific object names in the workspace only.

Add one paragraph distinguishing synced read-only snapshots used to serve lakehouse data from operational tables that remain in Postgres as the source of truth.

## Cleanup

The notebook creates only the synthetic Unity Catalog source table. Do not delete a Lakebase project, branch, or database for this assignment. If you created a synced table with authorization, remove only that assignment sync after saving evidence and confirming no one depends on it. Drop the synthetic source table only when the dependent labs are complete.
