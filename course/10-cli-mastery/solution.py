# Databricks notebook source
# Worked solution for Assignment 10. Run the commands in a local terminal.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 10 — worked solution
# MAGIC
# MAGIC The walkthrough commands with their placeholders, then an example deliverable: illustrative values, not a live run.

# COMMAND ----------
# MAGIC %md
# MAGIC Walkthrough commands from the repository root, with their placeholders:
# MAGIC
# MAGIC ```bash
# MAGIC set -a; source .env; set +a
# MAGIC databricks --version
# MAGIC databricks auth switch --profile course
# MAGIC databricks auth describe --profile course
# MAGIC databricks workspace list '/Workspace/Users/<your-email>'
# MAGIC databricks workspace export-dir '<workspace-path>' '<local-path>'
# MAGIC databricks jobs list -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | .settings.name'
# MAGIC databricks bundle run --target dev sample_job
# MAGIC JOB_NAME='[dev <workspace-user-short-name>] sample_job'
# MAGIC databricks jobs list --name "$JOB_NAME" -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | [.settings.name, (.job_id | tostring)] | @tsv'
# MAGIC JOB_ID='<job-id from the matching row>'
# MAGIC databricks jobs get "$JOB_ID" -o json | jq '{job_id, name: .settings.name}'
# MAGIC databricks jobs list-runs --job-id "$JOB_ID" --limit 1 -o json
# MAGIC RUN_ID='<run-id from the first result>'
# MAGIC databricks jobs get-run "$RUN_ID" -o json | jq '{run_id, start_time, status, state}'
# MAGIC databricks fs ls "dbfs:/Volumes/$BUNDLE_VAR_catalog/$BUNDLE_VAR_schema/playbook_files"
# MAGIC ```

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC - CLI: `<installed version>`; profile: `course`; host: `<workspace-host>`; auth type: `<observed type>`.
# MAGIC - Workspace export: `<workspace-path>` → `<local-path>`, notebook source files found.
# MAGIC - Job: `[dev <workspace-user-short-name>] sample_job`; job ID: `<job-id>`.
# MAGIC - Latest run `<run-id>`: `state.life_cycle_state` `<observed value>`; `state.result_state` `<observed value>`.
# MAGIC - Volume: `dbfs:/Volumes/<catalog>/<schema>/playbook_files`; expected sample file listed.
# MAGIC - CI/CD command: `databricks bundle validate --target dev`, to catch configuration errors before deployment.
