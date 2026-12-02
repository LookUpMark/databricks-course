# Databricks notebook source
# Assignment 10 — CLI Mastery.
# Companion notebook for the terminal CLI walkthrough. The deliverable is the
# executed command sequence and observed results recorded in this notebook.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 10 — Databricks CLI Mastery
# MAGIC
# MAGIC Run the CLI walkthrough of the lesson in a local Bash terminal, step by step, and record the redacted
# MAGIC transcript as the Deliverable lists it.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Environment: one local Bash terminal at the repository root for all steps, the Databricks CLI with `jq`,
# MAGIC the topic 09 `.env` and deployed dev job, and the topic 02 Volume.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Set up the terminal and check the CLI version and profile
# MAGIC
# MAGIC 1. At the repository root, load the topic 09 `.env` values and make `course` the default profile. The
# MAGIC    first line is only for a missing profile; `<workspace-url>` is your workspace host:
# MAGIC
# MAGIC ```bash
# MAGIC databricks auth login --host 'https://<workspace-url>' --profile course
# MAGIC set -a; source .env; set +a
# MAGIC databricks auth switch --profile course
# MAGIC databricks auth profiles
# MAGIC ```
# MAGIC
# MAGIC 2. Check the CLI version and which profile is in use:
# MAGIC
# MAGIC ```bash
# MAGIC databricks --version
# MAGIC databricks auth describe --profile course
# MAGIC ```
# MAGIC
# MAGIC 3. Note the CLI version, the profile and its authentication type, and the workspace as `<workspace-host>`.
# MAGIC    Never paste tokens or unmasked authentication output.
# MAGIC
# MAGIC Wrong workspace shown: LESSON.md, section "Confirm workspace context before interpreting output".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — List your user folder and export a course folder
# MAGIC
# MAGIC 1. Pick the course folder to export (`<workspace-path>`) and a local directory that you own
# MAGIC    (`<local-path>`).
# MAGIC 2. Run both commands with your own values in place of `<your-email>` and the two placeholders:
# MAGIC
# MAGIC ```bash
# MAGIC databricks workspace list '/Workspace/Users/<your-email>'
# MAGIC databricks workspace export-dir '<workspace-path>' '<local-path>'
# MAGIC ```
# MAGIC
# MAGIC 3. Open the local directory and check that the notebook source files arrived. Record the outcome with
# MAGIC    the two placeholders, not the real paths.
# MAGIC
# MAGIC Which folder is safe to export and where the files land: LESSON.md, section "Confirm workspace context before interpreting output".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — List the workspace jobs and print their names
# MAGIC
# MAGIC 1. In the same terminal, paste `databricks jobs list -o json` alone: note whether the top level of the
# MAGIC    response is an array or an object with a `jobs` key.
# MAGIC 2. Then paste the piped command; its `if` handles both shapes:
# MAGIC
# MAGIC ```bash
# MAGIC databricks jobs list -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | .settings.name'
# MAGIC ```
# MAGIC
# MAGIC 3. The output has one job name per line. Find the sample job deployed in topic 09: Step 5 filters on
# MAGIC    that exact display name.
# MAGIC 4. Keep real job names out of your notes.
# MAGIC
# MAGIC Response shape and `jq` filter: LESSON.md, section "Trace a run from its definition to its outcome".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Run the deployed sample job
# MAGIC
# MAGIC 1. Run the sample job that topic 09 deployed, and wait for the command to return with the run URL:
# MAGIC
# MAGIC ```bash
# MAGIC databricks bundle run --target dev sample_job
# MAGIC ```
# MAGIC
# MAGIC 2. Note the run ID in the output and write `<run-id>` in saved notes: Step 6 inspects the latest listed
# MAGIC    run and compares it with this one.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Find the development job by name and get its ID
# MAGIC
# MAGIC 1. In `JOB_NAME`, replace `<workspace-user-short-name>` with the short name your workspace shows for
# MAGIC    this command, then paste:
# MAGIC
# MAGIC ```bash
# MAGIC JOB_NAME='[dev <workspace-user-short-name>] sample_job'
# MAGIC databricks jobs list --name "$JOB_NAME" -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | [.settings.name, (.job_id | tostring)] | @tsv'
# MAGIC ```
# MAGIC
# MAGIC 2. The output gives a name and a job ID. Check that the name equals `JOB_NAME`, put its `job_id` in
# MAGIC    `JOB_ID`, then paste:
# MAGIC
# MAGIC ```bash
# MAGIC JOB_ID='<job-id from the matching row>'
# MAGIC databricks jobs get "$JOB_ID" -o json | jq '{job_id, name: .settings.name}'
# MAGIC ```
# MAGIC
# MAGIC 3. In your notes, record the job under its redacted name `[dev <workspace-user-short-name>] sample_job` and the ID
# MAGIC    `<job-id>`.
# MAGIC
# MAGIC The `--name` filter needs the complete name and ignores case.
# MAGIC No row returned: LESSON.md, section "Trace a run from its definition to its outcome".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Inspect the latest run and its status
# MAGIC
# MAGIC 1. List only the latest run of the job. The output starts with the most recent run:
# MAGIC
# MAGIC ```bash
# MAGIC databricks jobs list-runs --job-id "$JOB_ID" --limit 1 -o json
# MAGIC ```
# MAGIC
# MAGIC 2. Its `run_id` goes in `RUN_ID`. Before that, compare the ID and start time with your Step 4 run:
# MAGIC    another run may have started since. Then paste:
# MAGIC
# MAGIC ```bash
# MAGIC RUN_ID='<run-id from the first result>'
# MAGIC databricks jobs get-run "$RUN_ID" -o json | jq '{run_id, start_time, status, state}'
# MAGIC ```
# MAGIC
# MAGIC 3. In the get-run output, read `state.life_cycle_state` always, and `state.result_state` once the run
# MAGIC    has finished. Those two values live in `state` (which the API marks deprecated in favor of
# MAGIC    `status`); `status` itself has no `life_cycle_state` or `result_state`. Write `<run-id>` in saved notes.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 7 — List the topic 02 Volume
# MAGIC
# MAGIC 1. In the same terminal, so that the `.env` values loaded in Step 1 are set, paste:
# MAGIC
# MAGIC ```bash
# MAGIC databricks fs ls "dbfs:/Volumes/$BUNDLE_VAR_catalog/$BUNDLE_VAR_schema/playbook_files"
# MAGIC ```
# MAGIC
# MAGIC 2. Check that `hello.txt` is listed.
# MAGIC 3. In your notes, give just this outcome, with the real catalog and schema replaced by `<catalog>` and
# MAGIC    `<schema>`.
# MAGIC
# MAGIC Why the listing can fail: LESSON.md, section "Confirm workspace context before interpreting output".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 8 — Record the transcript and choose a CI/CD command
# MAGIC
# MAGIC In a new Markdown cell below this one, put the transcript and key outputs of Steps 1 to 7, redacted.
# MAGIC End with one Databricks CLI command for CI/CD and the reason for choosing it. Do not create a shell script.
# MAGIC
# MAGIC In it, every real value becomes a placeholder:
# MAGIC
# MAGIC - Workspace host and account names
# MAGIC - Paths and URLs
# MAGIC - Job names and IDs
# MAGIC - Catalog and schema values
# MAGIC
# MAGIC No tokens, client secrets or unmasked authentication output.
# MAGIC
# MAGIC **Your answer:**
# MAGIC
# MAGIC Which command belongs in CI/CD: LESSON.md, section "Choose what to put in CI/CD".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Submit the Step 8 cell, with placeholders only:
# MAGIC
# MAGIC - CLI version, profile, authentication type and the workspace as `<workspace-host>`.
# MAGIC - Export confirmation: `<workspace-path>` exported to `<local-path>`, notebook source files found.
# MAGIC - The job `[dev <workspace-user-short-name>] sample_job` with `<job-id>`, and its run `<run-id>` with the lifecycle
# MAGIC   and result states observed.
# MAGIC - The Volume listing, with `<catalog>` and `<schema>`.
# MAGIC - One Databricks CLI command for CI/CD and its purpose.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC This assignment leaves nothing to remove in the workspace. Delete the local export when you no longer need
# MAGIC it as evidence.
# MAGIC No later topic uses the dev job and pipeline of topic 09: to remove them, follow the topic 09 lesson,
# MAGIC section "Cleanup".
