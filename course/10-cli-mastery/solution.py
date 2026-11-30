# Databricks notebook source
# Worked solution for Assignment 10. Run the commands in a local terminal.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 10 — Worked solution
# MAGIC
# MAGIC This example shows the command walkthrough and the evidence to record. Run the commands from
# MAGIC the repository root using the `.env` configured in topic 09. Replace the example paths, job
# MAGIC name, and IDs with values from your workspace.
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
# MAGIC databricks jobs get-run "$RUN_ID" -o json | jq '{run_id, start_time, status}'
# MAGIC databricks fs ls "dbfs:/Volumes/$BUNDLE_VAR_catalog/$BUNDLE_VAR_schema/playbook_files"
# MAGIC ```
# MAGIC
# MAGIC `jobs list-runs` returns runs in descending start-time order, so the first result is the latest.
# MAGIC Record `status.life_cycle_state` and, for a completed run, `status.result_state`. The API marks
# MAGIC the older `state` field as deprecated. The CLI `--name` filter is exact and case-insensitive.
# MAGIC See the [Databricks jobs CLI reference](https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands)
# MAGIC and [Jobs API run fields](https://docs.databricks.com/api/jobs/v2/run).

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable (illustrative)
# MAGIC
# MAGIC Record a redacted command transcript and output summary in the companion notebook.
# MAGIC This sample uses placeholders and is not a live run. Keep hosts, paths, names, IDs, and
# MAGIC URLs from your workspace out of shared notes.
# MAGIC
# MAGIC - CLI: `<installed version>`; profile: `course`; host: `<workspace-host>`; auth type: `<observed type>`.
# MAGIC - Workspace export: completed; notebook source files found in `<local-path>`.
# MAGIC - Job: `[dev <workspace-user>] sample_job`; job ID: `<job-id>`.
# MAGIC - Latest run ID: `<run-id>`; lifecycle status: `<observed life_cycle_state>`; result: `<observed result_state>`.
# MAGIC - Volume: `dbfs:/Volumes/<catalog>/<schema>/playbook_files`; expected sample file listed.
# MAGIC - CI/CD command: `databricks bundle validate --target dev`, to catch bundle configuration errors before deployment.
# MAGIC
# MAGIC Do not include tokens, client secrets, or unmasked authentication output.
