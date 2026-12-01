# Databricks notebook source
# Assignment 10 - CLI Mastery.
# Companion notebook for the terminal CLI walkthrough. The deliverable is the
# executed command sequence and observed results recorded in this notebook.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 10 — CLI Mastery
# MAGIC
# MAGIC **Goal**: drive Databricks entirely from the terminal.
# MAGIC
# MAGIC Run the commands in your shell; paste key outputs into the deliverable cell.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Identify the CLI workspace and identity before inspecting or changing resources.
# MAGIC - Use job, run, workspace and Volume identifiers in the right commands.
# MAGIC - Build a redacted command transcript and choose a reproducible CI/CD check.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Open a local Bash terminal at the repository root. Install the supported Databricks CLI and `jq`, select the approved `course` profile, and load the topic 09 `.env` variables. Keep the deployed dev job and the topic 02 Volume available.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Confirm workspace context before interpreting output
# MAGIC
# MAGIC Databricks CLI commands operate through unified authentication. A profile identifies connection settings and authentication for one context, while the repository's `.env` supplies bundle variable values for this exercise. They answer different questions. Verify the workspace and authentication type with `databricks auth describe --profile course`, verify the current selection, and inspect any inherited environment settings if the CLI points elsewhere. Redact workspace host and user information before sharing the transcript.
# MAGIC
# MAGIC Local workspace export writes files to the machine running the command. Choose a local output directory that you own and inspect only the course folder you intend to export. The workspace path passed to export identifies the remote folder. A Volume path in `databricks fs ls` identifies governed data and begins with `dbfs:/Volumes/`. It requires Volume privileges and does not become readable simply because the workspace export succeeded.
# MAGIC
# MAGIC | Command family | Identifier to supply | Evidence to record |
# MAGIC |---|---|---|
# MAGIC | `workspace export-dir` | Workspace folder and local output path | Export contains the expected notebook source. |
# MAGIC | `jobs get` | Numeric job ID | Job name and stable job ID. |
# MAGIC | `jobs get-run` | Numeric run ID | Observed lifecycle and result for this execution. |
# MAGIC | `bundle run` | Bundle resource key and target | URL or ID for a concrete development run. |
# MAGIC | `fs ls` | Fully qualified Volume path | Expected `hello.txt` entry. |

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Trace a run from its definition to its outcome
# MAGIC
# MAGIC The bundle key `sample_job` selects the job within the local bundle. The CLI's job list exposes its deployed display name and job ID. Running the job produces a separate run ID. Use the ID returned by your invocation when you want to inspect that specific run. If you use the latest listed run, compare the ID and start time because another run may have started since your own.
# MAGIC
# MAGIC The walkthrough requests JSON so you can select only the fields needed for evidence. Inspect top-level structure and required fields first, then use `jq` to project the job name, job ID or run status. The sample normalizes list responses that are arrays or contain a `jobs` property. A missing result may indicate the name is wrong, the current context is wrong or no matching job is visible to that identity.
# MAGIC
# MAGIC A run's lifecycle tells you whether it is pending, active or finished. The result tells you the terminal outcome when available. Starting and receiving a run ID is not equivalent to observing success. If a run fails, use the corresponding task details and logs to identify which step failed. Summarize the result using placeholders rather than exporting the whole payload.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Choose what to put in CI/CD
# MAGIC
# MAGIC A repository check such as `databricks bundle validate --target dev` detects some invalid targets and configuration assumptions before deployment. Pass required variables from the pipeline environment and use an approved workload identity for automation. Include the CLI version in the run log so someone can reproduce the command locally. Validation provides evidence about configuration resolution. A deployed job run and task checks provide different evidence about execution and data access.
# MAGIC
# MAGIC Decide which phase is allowed to create or update resources. For a smoke test, choose a development job and verify its run status and one expected output under the intended run identity. Put production target selection and trigger configuration in the release plan. Keep log fields small and remove workspace identifiers before copying evidence into the exercise notebook.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Run `databricks --version` and confirm your workspace and authentication type with `databricks auth describe --profile course`.
# MAGIC 2. Run `databricks workspace list` for your user folder, then `databricks workspace export-dir` for the course folder and a local destination you own.
# MAGIC 3. Run `databricks bundle run --target dev sample_job`. Find the exact development job with `databricks jobs list --name` and use the returned job ID with `databricks jobs get`.
# MAGIC 4. Inspect the new run using its run ID and `databricks jobs get-run`. Compare its lifecycle and result with the UI.
# MAGIC 5. List `dbfs:/Volumes/<catalog>/<schema>/playbook_files` with `databricks fs ls` using the actual catalog and schema. Confirm `hello.txt` and record the redacted transcript.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Lesson cheatsheet
# MAGIC
# MAGIC | Group | Typical use |
# MAGIC |---|---|
# MAGIC | `bundle validate/deploy/run/destroy` | IaC loop for this repo |
# MAGIC | `workspace list/export/export-dir` | notebooks in/out of the workspace |
# MAGIC | `jobs list / bundle run` | trigger and inspect runs |
# MAGIC | `fs ls` | DBFS and `/Volumes/...` paths |
# MAGIC | `pipelines list` | Lakeflow Spark Declarative Pipelines |
# MAGIC | `lakeview list` / `lakeview get` | AI/BI Dashboards |
# MAGIC | `auth login/switch/profiles/describe` | configure and debug authentication |
# MAGIC
# MAGIC Set the CLI default for this computer with `databricks auth switch --profile course`.
# MAGIC Use `DATABRICKS_CONFIG_PROFILE=course` to select it explicitly for a shell session.
# MAGIC Scripting tips: add `-o json`, inspect the JSON shape, check exit codes, and never log token values.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Walkthrough — run these commands locally (not `%sh`)
# MAGIC
# MAGIC ```bash
# MAGIC databricks --version
# MAGIC databricks auth switch --profile course
# MAGIC databricks auth profiles
# MAGIC databricks auth describe --profile course
# MAGIC databricks workspace export-dir '/Workspace/Users/your-email/databricks-course' ./course-copy
# MAGIC databricks jobs list -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | .settings.name'
# MAGIC # Use the .env values configured in topic 09:
# MAGIC set -a; source .env; set +a
# MAGIC databricks bundle run --target dev sample_job  # DAB dev display: [dev <workspace-user-short-name>] sample_job
# MAGIC JOB_NAME='[dev <workspace-user-short-name>] sample_job'
# MAGIC databricks jobs list --name "$JOB_NAME" -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | [.settings.name, (.job_id | tostring)] | @tsv'
# MAGIC JOB_ID='<job-id from the matching row>'
# MAGIC databricks jobs get "$JOB_ID" -o json | jq '{job_id, name: .settings.name}'
# MAGIC databricks jobs list-runs --job-id "$JOB_ID" --limit 1 -o json
# MAGIC RUN_ID='<run-id from the first result>'
# MAGIC databricks jobs get-run "$RUN_ID" -o json | jq '{run_id, start_time, status}'
# MAGIC databricks fs ls "dbfs:/Volumes/$BUNDLE_VAR_catalog/$BUNDLE_VAR_schema/playbook_files"
# MAGIC ```

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Identify the profile and workspace used, the job definition ID, and the observed run ID as distinct values. Confirm the local export and the governed Volume listing independently, and record the observed run result.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Run the commands in the walkthrough and add a Markdown cell with the command transcript and
# MAGIC key outputs: CLI version and authentication type, workspace export confirmation, redacted job/run
# MAGIC references and observed status, and redacted volume path. This command walkthrough is the deliverable;
# MAGIC do not create a shell script.
# MAGIC
# MAGIC Also name one Databricks CLI command you would use in CI/CD and explain why. Remove any
# MAGIC token values and workspace-specific hosts, paths, names, IDs, or URLs from the recorded output.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the local export while you need its evidence. Remove your own export when finished. Follow the topic 09 cleanup instructions before removing the deployed development resources.
