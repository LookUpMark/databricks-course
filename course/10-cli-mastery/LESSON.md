# Assignment 10 — Databricks CLI Mastery

Worked example: [solution notebook](solution.py).

## Before you start

Open the [companion notebook](databricks_notebook_source.py), but run the Databricks CLI commands in a local Bash terminal, not a notebook `%sh` cell, so the CLI uses your local authentication profile. Work from the repository root. Install the supported Databricks CLI and authenticate to the intended workspace with `databricks auth login --host 'https://<workspace-url>' --profile course` if the profile is not configured. Make `course` the CLI default with `databricks auth switch --profile course`, then check it with `databricks auth profiles` and `databricks auth describe --profile course`.

For bundle commands, use the `.env` values configured in [topic 09](../09-lakeflow-jobs/LESSON.md). In Bash, load them with `set -a; source .env; set +a`. Replace each angle-bracket item with a value from your workspace for command execution. Redact hosts, paths, names, IDs, and URLs before saving command output in a notebook; never paste tokens or unmasked authentication output.

## Walkthrough

1. Confirm the CLI version and active profile:
   ```bash
   databricks --version
   databricks auth describe --profile course
   ```
   Record the profile and authentication type. Use `<workspace-host>` in saved notes; keep credential values private.

2. List your workspace folder and export a course folder to a local directory:
   ```bash
   databricks workspace list '/Workspace/Users/<your-email>'
   databricks workspace export-dir '<workspace-path>' '<local-path>'
   ```
   Confirm the notebook source files are present in the local export. In saved notes, record the result and use `<workspace-path>` and `<local-path>` placeholders.

3. List workspace jobs as JSON, inspect the response shape, and print their names:
   ```bash
   databricks jobs list -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | .settings.name'
   ```

4. Run the deployed sample job from topic 09 and wait for the run URL and completion:
   ```bash
   databricks bundle run --target dev sample_job
   ```
   Use the run ID from the output for the following commands; write `<run-id>` in saved notes.

5. Find the deployed development job by its exact display name and inspect its ID:
   ```bash
   JOB_NAME='[dev <workspace-user-short-name>] sample_job'
   databricks jobs list --name "$JOB_NAME" -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | [.settings.name, (.job_id | tostring)] | @tsv'
   ```
   Replace the short-name placeholder with the value shown in your workspace for this command. Confirm the returned job name matches, then use its `job_id` in the next command. In saved notes, use `[dev <workspace-user>] sample_job` and `<job-id>`:
   ```bash
   JOB_ID='<job-id from the matching row>'
   databricks jobs get "$JOB_ID" -o json | jq '{job_id, name: .settings.name}'
   ```
   The CLI `--name` filter is exact and case-insensitive. See the [Databricks jobs CLI reference](https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands).

6. Inspect the latest run and its status:
   ```bash
   databricks jobs list-runs --job-id "$JOB_ID" --limit 1 -o json
   ```
   The command lists runs in descending start-time order, so the first item is the latest run. Use its `run_id` to inspect the run details; redact it in saved notes:
   ```bash
   RUN_ID='<run-id from the first result>'
   databricks jobs get-run "$RUN_ID" -o json | jq '{run_id, start_time, status}'
   ```
   Record `status.life_cycle_state` and, for a completed run, `status.result_state`. The API marks the older `state` field as deprecated. See the [jobs CLI reference](https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands) and [Jobs API run fields](https://docs.databricks.com/api/jobs/v2/run).

7. List the [topic 02 volume](../02-unity-catalog/LESSON.md) using the catalog and schema from `.env`:
   ```bash
   databricks fs ls "dbfs:/Volumes/$BUNDLE_VAR_catalog/$BUNDLE_VAR_schema/playbook_files"
   ```
   Confirm the expected sample file is present. Save only that result with `<catalog>` and `<schema>` placeholders.

8. Add a Markdown cell to the companion notebook with a redacted command transcript and key outputs: CLI version and profile/authentication type, export confirmation, job type, run status, volume listing, and one Databricks CLI command you would put in CI/CD and why. Replace workspace hosts, paths, account names, job names, IDs, and catalog/schema values with placeholders. The walkthrough execution and its recorded results are the deliverable; do not create a shell script.

## Check your work

The workspace export and volume listing succeed, and the notebook records the observed status and a CI/CD command with workspace-specific values redacted.

## Worked solution

Compare your command sequence and example evidence with [solution.py](solution.py). Use actual values to run commands; keep workspace-specific values redacted in saved evidence.

## Cleanup

This lesson reuses the development bundle from topic 09 and creates no local script. Keep or remove the local workspace export as needed. Follow the [topic 09 bundle cleanup instructions](../09-lakeflow-jobs/LESSON.md) when you no longer need the deployed job and pipeline.
