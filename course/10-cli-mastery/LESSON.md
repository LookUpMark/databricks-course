# Assignment 10 — Databricks CLI Mastery

Worked example: [solution notebook](solution.py).

## Learning goals

- Identify the CLI workspace and identity before inspecting or changing resources.
- Use job, run, workspace and Volume identifiers in the right commands.
- Build a redacted command transcript and choose a reproducible CI/CD check.

## Before you start

Open the [companion notebook](databricks_notebook_source.py), but run the Databricks CLI commands in a local Bash terminal, not a notebook `%sh` cell, so the CLI uses your local authentication profile. Work from the repository root. Install the supported Databricks CLI and authenticate to the intended workspace with `databricks auth login --host 'https://<workspace-url>' --profile course` if the profile is not configured. Make `course` the CLI default with `databricks auth switch --profile course`, then check it with `databricks auth profiles` and `databricks auth describe --profile course`.

The walkthrough also filters JSON output with `jq`, so install `jq` as well.

For bundle commands, use the `.env` values configured in [topic 09](../09-lakeflow-jobs/LESSON.md). In Bash, load them with `set -a; source .env; set +a`. Replace each angle-bracket item with a value from your workspace for command execution. Redact hosts, paths, names, IDs, and URLs before saving command output in a notebook; never paste tokens or unmasked authentication output.

## 1. Confirm workspace context before interpreting output

Databricks CLI commands operate through unified authentication. A profile identifies connection settings and authentication for one context, while the repository's `.env` supplies bundle variable values for this exercise. They answer different questions. Verify the workspace and authentication type with `databricks auth describe --profile course`, verify the current selection, and inspect any inherited environment settings if the CLI points elsewhere. Redact workspace host and user information before sharing the transcript.

Local workspace export writes files to the machine running the command. Choose a local output directory that you own and inspect only the course folder you intend to export. The workspace path passed to export identifies the remote folder. A Volume path in `databricks fs ls` identifies governed data and begins with `dbfs:/Volumes/`. It requires Volume privileges and does not become readable simply because the workspace export succeeded.

| Command family | Identifier to supply | Evidence to record |
|---|---|---|
| `workspace export-dir` | Workspace folder and local output path | Export contains the expected notebook source. |
| `jobs get` | Numeric job ID | Job name and stable job ID. |
| `jobs get-run` | Numeric run ID | Observed lifecycle and result for this execution. |
| `bundle run` | Bundle resource key and target | URL or ID for a concrete development run. |
| `fs ls` | Fully qualified Volume path | Expected `hello.txt` entry. |

Other command families of the CLI, with their typical use:

| Command family | Typical use |
|---|---|
| `bundle validate`, `deploy`, `run` and `destroy` | Infrastructure as code loop for this repository |
| `lakeview list` / `lakeview get` | AI/BI Dashboards |

## 2. Trace a run from its definition to its outcome

The bundle key `sample_job` selects the job within the local bundle. The CLI's job list exposes its deployed display name and job ID. Running the job produces a separate run ID. Use the ID returned by your invocation when you want to inspect that specific run. If you use the latest listed run, compare the ID and start time because another run may have started since your own.

The walkthrough requests JSON so you can select only the fields needed for evidence. Inspect top-level structure and required fields first, then use `jq` to project the job name, job ID or run status. The sample normalizes list responses that are arrays or contain a `jobs` property. A missing result may indicate the name is wrong, the current context is wrong or no matching job is visible to that identity.

A run's lifecycle tells you whether it is pending, active or finished. The result tells you the terminal outcome when available. Starting and receiving a run ID is not equivalent to observing success. If a run fails, use the corresponding task details and logs to identify which step failed. Summarize the result using placeholders rather than exporting the whole payload.

## 3. Choose what to put in CI/CD

A repository check such as `databricks bundle validate --target dev` detects some invalid targets and configuration assumptions before deployment. Pass required variables from the pipeline environment and use an approved workload identity for automation. Include the CLI version in the run log so someone can reproduce the command locally. Validation provides evidence about configuration resolution. A deployed job run and task checks provide different evidence about execution and data access.

The CLI resolves its connection from standard environment variables, so the workflow maps repository secrets to `DATABRICKS_HOST` and either `DATABRICKS_TOKEN` or a service principal's client ID and secret; no profile file is needed on the runner. Where available, workload identity federation lets a GitHub Actions runner authenticate as a service principal with a short-lived token instead of a stored secret. See [GitHub Actions with asset bundles](https://docs.databricks.com/aws/en/dev-tools/ci-cd/github), [workload identity federation](https://docs.databricks.com/aws/en/dev-tools/auth/provider-github), and [CLI authentication](https://docs.databricks.com/aws/en/dev-tools/cli/authentication).

Decide which phase is allowed to create or update resources. For a smoke test, choose a development job and verify its run status and one expected output under the intended run identity. Put production target selection and trigger configuration in the release plan. Keep log fields small and remove workspace identifiers before copying evidence into the exercise notebook.

When one bundle serves several target workspaces, two bundle features reduce hand-maintained per-target values. A variable with a `lookup` resolves the ID of a named object — for example a job policy or SQL warehouse — in the target workspace at deploy time, useful when the name is stable across workspaces but the ID is not. The `sync` mapping controls which local files reach the workspace: exclude bulky data folders, or include shared code that lives outside the bundle root. See [bundle variables](https://docs.databricks.com/aws/en/dev-tools/bundles/variables) and [bundle settings](https://docs.databricks.com/aws/en/dev-tools/bundles/settings).

When a CI/CD pipeline or a script runs the CLI, check the exit code of each command.

Further viewing: a Databricks Summit session on [advanced asset bundles with GitHub Actions](https://www.youtube.com/watch?v=XumUXF1e6RI) walks a full pipeline — validate on a pull request, then deploy and run integration tests per target — and shows environment-based secrets, variable overrides at deploy time, variable lookups, and the bundle `sync` settings in the workflow files.

## 4. Guided walkthrough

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
   Note the run ID that the output shows, and write `<run-id>` in saved notes; the next two items take their `job_id` and `run_id` from their own list commands.

5. Find the deployed development job by its exact display name and inspect its ID:
   ```bash
   JOB_NAME='[dev <workspace-user-short-name>] sample_job'
   databricks jobs list --name "$JOB_NAME" -o json | jq -r '(if type == "array" then . else .jobs // [] end)[] | [.settings.name, (.job_id | tostring)] | @tsv'
   ```
   Replace the short-name placeholder with the value shown in your workspace for this command. Confirm the returned job name matches, then use its `job_id` in the next command. In saved notes, use `[dev <workspace-user-short-name>] sample_job` and `<job-id>`:
   ```bash
   JOB_ID='<job-id from the matching row>'
   databricks jobs get "$JOB_ID" -o json | jq '{job_id, name: .settings.name}'
   ```
   The CLI `--name` filter is exact and case-insensitive. See the [Databricks jobs CLI reference](https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands).

6. Inspect the latest run and its status:
   ```bash
   databricks jobs list-runs --job-id "$JOB_ID" --limit 1 -o json
   ```
   The command lists runs in descending order by end time, falling back to start time for a run that has not finished, so the first item is the latest run. Use its `run_id` to inspect the run details; redact it in saved notes:
   ```bash
   RUN_ID='<run-id from the first result>'
   databricks jobs get-run "$RUN_ID" -o json | jq '{run_id, start_time, status, state}'
   ```
   The run details carry both values in the `state` object: `state.life_cycle_state` is always present, and `state.result_state` appears once the run has reached a terminal state. The API marks that `state` object as deprecated in favor of `status`, whose `state` value reports a single coarser state. See the [jobs CLI reference](https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands) and [Jobs API run fields](https://docs.databricks.com/api/jobs/v2/run).

7. List the [topic 02 volume](../02-unity-catalog/LESSON.md) using the catalog and schema from `.env`:
   ```bash
   databricks fs ls "dbfs:/Volumes/$BUNDLE_VAR_catalog/$BUNDLE_VAR_schema/playbook_files"
   ```
   Confirm the expected sample file is present. Save only that result with `<catalog>` and `<schema>` placeholders.

8. Add a Markdown cell to the companion notebook with a redacted command transcript and key outputs: CLI version and profile/authentication type, export confirmation, job type, run status, volume listing, and one Databricks CLI command you would put in CI/CD and why. Replace workspace hosts, paths, account names, job names, IDs, and catalog/schema values with placeholders. The walkthrough execution and its recorded results are the deliverable; do not create a shell script.

## Check your work

The workspace export and volume listing succeed, and the notebook records the observed status and a CI/CD command with workspace-specific values redacted.

Identify the profile and workspace used, the job definition ID, and the observed run ID as distinct values. Confirm the local export and the governed Volume listing independently, and record the observed run result.

## Deliverable

Submit the redacted command transcript in the companion notebook. Include CLI version, authentication type, export confirmation, run lifecycle and result, Volume listing, and one command you would use in CI/CD with its purpose.

## Cleanup

This lesson reuses the development bundle from topic 09 and creates no local script. Keep or remove the local workspace export as needed. Follow the [topic 09 bundle cleanup instructions](../09-lakeflow-jobs/LESSON.md) when you no longer need the deployed job and pipeline.
