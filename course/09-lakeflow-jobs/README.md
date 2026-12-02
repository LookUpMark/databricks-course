# Assignment 09 — Lakeflow Jobs

Deploy and inspect a development job run and its task graph.

## Materials

- [Step-by-step lesson](LESSON.md)
- [Databricks notebook](databricks_notebook_source.py)
- [Worked solution notebook](solution.py)

## Exercise and deliverable

Follow the lesson, complete the notebook exercises, and submit the requested evidence:

- Redacted job URL and run/task ID placeholders in a Markdown cell.
- A separate three-task ingest → train → evaluate DAG design (task types, dependencies, retry policy).
- What development mode changed in the deployed resource names and trigger state.

## Access, expected result, and cleanup

Use the `course` CLI profile and the privileges in the [lesson](LESSON.md#before-you-start). Configure the ignored root `.env` from `.env.example` if needed; the Go Task Databricks commands load it automatically. Validate and deploy `dev` from the repository root, then run `sample_job` with its deployed defaults. Open the run URL, or find `[dev <workspace-user-short-name>] sample_job` in **Jobs & Pipelines**. Verify the job and task IDs in the UI, then use redacted placeholders in saved evidence. Inspect the two parallel downstream tasks in the run graph before [cleaning up](../../README.md#run-the-bundle).
