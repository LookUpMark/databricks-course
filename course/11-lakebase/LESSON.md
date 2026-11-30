# Assignment 11 — Lakebase

Worked example: [solution notebook](solution.py).

## Before you start
Open the [assignment notebook](databricks_notebook_source.py), use the personal schema from [topic 02](../02-unity-catalog/LESSON.md), and set its `catalog` and `schema` widgets. The notebook creates and verifies only a synthetic Unity Catalog table. Choose the Lakebase path below before doing any Postgres work. If a same-named source table has different schema or data, use a personal lab schema without that table. A synced table is optional and must be authorized by the workspace assignment.

## Choose your Lakebase project path

Start with `databricks postgres list-projects` using the course profile. A new Free Edition account might not have a project yet; Free Edition allows one Lakebase project per account ([current limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)).

- **Free Edition, one project listed:** reuse that project. Do not create another.
- **Free Edition, no projects listed:** only when `list-projects` succeeds and returns no projects, create the account's single project. Do not create another project if one is already listed.

  **Create it in the UI:**

  1. In the workspace, open the app switcher in the upper-right corner and select **Lakebase Postgres**.
  2. In **Lakebase Postgres**, click **New project**.
  3. For **Project name**, enter `lakebase-course`. It must start with a lowercase letter and contain only lowercase letters, numbers, and hyphens; do not use spaces or uppercase letters. If the form has a separate **Display name** field, you can enter a friendly name such as `Lakebase Course` there.
  4. Keep the suggested Postgres version unless the instructor says otherwise. The region is set automatically to the workspace region.
  5. Click **Create project** and wait for creation to finish. The new project starts with a `production` branch and a `databricks_postgres` database.
  6. Confirm the project appears in the list. Use the actual project ID shown there for the branch command below.

  For Databricks' UI walkthrough, see [Manage projects](https://docs.databricks.com/aws/en/oltp/projects/manage-projects).

  **Or create it with the CLI from the repository root (PowerShell):**

  ```powershell
  databricks postgres create-project lakebase-course --json '@course/11-lakebase/project-request.json'
  ```

  Here `lakebase-course` is the project ID; the JSON file's `display_name` is a separate, human-readable label. Wait for creation to finish, then run `databricks postgres list-projects` again. Do not run the CLI create command if a project is already listed.

- **Instructor-managed or other shared workspace:** use only the project assigned by the instructor or administrator. Do not create a project in a shared workspace unless they explicitly authorize it. If none is assigned, skip the Lakebase operations and complete the Unity Catalog exercise.
- **Command error, missing feature, or permission denied:** this is not an empty project list. Do not attempt project creation; record that Lakebase is unavailable or access is missing, then complete the Unity Catalog exercise.

## Walkthrough
1. For the project selected or created above, copy its actual project ID into `databricks postgres list-branches projects/<PROJECT_ID>`, replacing `<PROJECT_ID>` and removing the brackets. Run the branch command only for a project that was listed. Note whether a branch is available. Keep actual project IDs out of saved notes. If the command is unavailable, record that limitation; do not use undocumented REST paths.
2. Run the UC source-table cell and inspect `lakebase_source`. Confirm its three synthetic rows and columns (`user_id`, `segment`, `engagement_score`, `last_seen_date`). This is the source whose data the synced table would copy.
3. In the workspace app launcher, open **Lakebase** (or **Postgres** if that is the displayed product name). Select the project and its `production` branch (or the branch assigned for the course), then note the selected database. Use placeholders in saved notes.
4. In **Catalog Explorer**, navigate to the source table and choose **Create** → **Synced table** if available. Select the destination catalog and schema and enter a configurable destination table name. Choose Lakebase Postgres **Autoscaling**, then select project, branch and database. For a snapshot, choose **On-demand** and expand **Advanced settings** to select **Snapshot** (Snapshot and Triggered are both On-demand modes). Review all settings before confirming. The initial load starts on creation; subsequent Snapshot syncs are manual or scheduled. Create only if the workspace assignment explicitly permits it. If the action or permission is unavailable, record that limitation.
5. If you created the sync, open the Lakebase SQL Editor and inspect the synced table using the destination name you selected. Run `SELECT * FROM <destination_schema>.<destination_table> LIMIT 10;`, replacing both placeholders with the actual schema and table shown for your sync and omitting the angle brackets. This is a read-only check; treat the synced copy as read-only.
6. Optionally register the Lakebase database in Unity Catalog only if authorized: in Catalog Explorer choose **Create a catalog**, select **Lakebase Postgres** and **Autoscaling**, then select project, branch and database. This requires metastore `CREATE CATALOG`; querying/browsing the resulting read-only catalog requires serverless SQL warehouse or serverless notebook/job compute. Pro and classic compute are unsupported. If unavailable, record that limitation.
7. Record which path applied (existing Free Edition project, newly created Free Edition project, assigned shared-workspace project, or Lakebase unavailable), whether a branch was available, whether you created a sync, and which real-system tables should be synced snapshots or operational Postgres sources of truth. Use `<project>`, `<branch>`, and `<synced-table>` placeholders; summarize permission failures without workspace identifiers. Do not invent a project or URL.

## Check your work
The synthetic source UC table is present. The project path and branch availability are recorded. If an authorized snapshot was created, it appears in the selected Lakebase branch and is queryable there; otherwise record why you skipped the sync.

## Deliverable
Record the applicable project path, redacted `<project>`, `<branch>`, and `<synced-table>` references (or why Lakebase/sync work was skipped), and one paragraph distinguishing synced read-only snapshots from Postgres source-of-truth tables. Keep actual IDs and names in the workspace only.

## Cleanup

The notebook creates only the synthetic Unity Catalog source table. Do not delete a Lakebase project or branch for this assignment. If you created a synced table with authorization, remove only that assignment sync after saving evidence and confirming no one depends on it; drop the source table only when the dependent labs are complete.
