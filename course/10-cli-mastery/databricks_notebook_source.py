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
# MAGIC ## Deliverable
# MAGIC
# MAGIC Run the commands in the walkthrough and add a Markdown cell with the command transcript and
# MAGIC key outputs: CLI version and authentication type, workspace export confirmation, redacted job/run
# MAGIC references and observed status, and redacted volume path. This command walkthrough is the deliverable;
# MAGIC do not create a shell script.
# MAGIC
# MAGIC Also name one Databricks CLI command you would use in CI/CD and explain why. Remove any
# MAGIC token values and workspace-specific hosts, paths, names, IDs, or URLs from the recorded output.
