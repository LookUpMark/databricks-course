# Assignment 09 — Lakeflow Jobs

[Worked example](solution.py)

## Learning goals

- Read a Lakeflow Jobs task graph and the separate dataset graph inside its pipeline.
- Trace configuration from a bundle target to a deployed resource and individual run.
- Inspect run evidence and design dependencies and retries for a production workflow.

## Before you start

Open the [companion notebook](databricks_notebook_source.py), follow the [bundle setup](../../README.md#run-the-bundle), and use an existing [personal Unity Catalog schema](../02-unity-catalog/LESSON.md). From the repository root, review the [job YAML](../../resources/sample_job.job.yml) and the [pipeline YAML](../../resources/playbook_etl.pipeline.yml). This walkthrough deploys and runs only the `dev` target.

The pipeline's run-as identity needs `USE CATALOG`, `USE SCHEMA`, and `CREATE MATERIALIZED VIEW` on the destination. It also needs `SELECT` on `samples.nyctaxi.trips` and usage privileges on the source catalog and schema. The job's identity needs usage privileges on the destination and read access to the same sample table for the wheel task. The deploying identity needs permission to create and run jobs and pipelines on serverless compute in the selected workspace. See [pipeline permissions](https://docs.databricks.com/aws/en/ldp/privileges) and [Unity Catalog requirements for pipelines](https://docs.databricks.com/aws/en/ldp/unity-catalog#requirements).

## 1. Read the two dependency graphs

A job is a definition, and each invocation creates a run with task-level results. The course job starts with `notebook_task`. Both `python_wheel_task` and `refresh_pipeline` depend on it. They can run in parallel after the prerequisite succeeds. The task types describe distinct execution entry points: a notebook path, a wheel package entry point, and a deployed pipeline ID.

The job editor also offers control-flow task types: a Run if task runs a dependent task only when an upstream outcome matches a condition such as all succeeded or at least one failed, an If/else task branches between two task sets, and a For each task repeats a nested task over an array of parameters, for example validating each file in a list. A run-job task can call another job for modularity. Runs are not limited to a fixed schedule: besides cron-style schedules, a job can start when new files arrive in a monitored location, when an indexed table or model updates, or continuously, where a run starts whenever the previous one completes or fails. See [task control flow](https://docs.databricks.com/aws/en/jobs/control-flow) and [schedules and triggers](https://docs.databricks.com/aws/en/jobs/triggers).

Inside the pipeline, Lakeflow resolves dependencies from reads between datasets. It can execute independent datasets in parallel. In the example the fares-by-zone aggregate reads `sample_trips_playbook`. The configured glob selects which source files to load. File order does not determine the execution graph. The definition of the downstream read is what establishes the dataset dependency.

When a job fails, identify the first failed task and distinguish downstream tasks that did not start. If the pipeline task fails, inspect the pipeline update and the dataset graph to locate the first failing transformation or destination operation. For example, a missing catalog in the pipeline configuration requires checking its deployed destination. Rerunning the upstream notebook with another widget value does not update that pipeline.

Further viewing: Databricks' short [Workflows product demo](https://www.youtube.com/watch?v=H2FS4ijpFZA) shows the task graph, cluster reuse, tags, schedules, notifications, the runs matrix, and repair-and-rerun of a failed run, and a Databricks session on [practical Workflows how-tos](https://www.youtube.com/watch?v=T9O0KmybUsU) builds a larger retail pipeline while covering Run if, If/else, For each, jobs-as-task, triggers, retries, and timeouts.

## 2. Track configuration across deployment and execution

Bundle variables are resolved for a target when the definition is validated and deployed. Here they set the pipeline's destination and provide defaults for job parameters. The `dev` target creates a personal resource namespace and development configuration. The YAML key `sample_job` selects the job within the bundle; the displayed name can have a development prefix.

| Configuration | When it is resolved | Where to check |
|---|---|---|
| CLI profile and `--target dev` | When selecting the workspace and bundle target | CLI output and the deployed development resource. |
| `BUNDLE_VAR_catalog` and `BUNDLE_VAR_schema` | When building deployed configuration | `.env`, validation output and pipeline destination settings. |
| Job catalog/schema overrides | At job run time | Run parameters, notebook widgets and wheel arguments. |
| Pipeline target catalog/schema | When deploying the pipeline definition | Pipeline settings and update output. |

Use the same catalog and schema in the bundle and job parameters for this lab. If you change the destination, update the bundle variables and redeploy. Verify the destination before starting a fresh run. The job and pipeline operations also depend on their run identities and grants. Confirm access to the sample source and creation access on the specific destination for those identities.

## 3. Design retries, validation and release ownership

Sketch an ingest → train → evaluate job with one contract per task. Ingest publishes a known data snapshot or version. Train reads that version and produces a model and run identifier. Evaluate reads the model and reports whether a predefined metric passes. Choose how to communicate these small identifiers between tasks and store the data and artifacts in governed locations.

Retry a transient compute or network failure when rerunning the task can safely reuse its input. Decide what to do when a write may have succeeded before an error was reported. An ingest that appends duplicate rows and a training task that registers duplicate candidates are examples requiring idempotent writes or unique run keys. A denied grant or invalid destination generally requires a configuration correction rather than repeated execution. Make retries and failure notifications explicit in your design.

The platform implements part of that design directly: task settings include configurable retries and an optional timeout, and notifications can be attached to a single task or to the whole job. When a run fails partway, repair-and-rerun re-executes only the unsuccessful tasks and their dependents inside the original run, leaving already-successful tasks alone, so a transient error such as a refused connection does not force reprocessing of long-running completed work. See [job notifications](https://docs.databricks.com/aws/en/jobs/notifications) and [repairing job failures](https://docs.databricks.com/aws/en/jobs/repair-job-failures).

Before deploying a production target, identify its deployment and run identities, root path, cluster or serverless settings, triggers and permissions. Review the resolved target, run a representative dev job and inspect all three task outputs. A successful deployment creates or updates definitions. A successful run demonstrates that the task graph executed under those settings.

## 4. Guided walkthrough

1. In the YAML, identify the `notebook_task`, `python_wheel_task`, and `refresh_pipeline` task types, parameters, compute configuration, and dependencies. The sample job YAML has no explicit retry policy; note this separately from the retry policy you choose for your design exercise. Note the job key `sample_job`.

   **Job task order:** `depends_on` in `sample_job.job.yml` makes `notebook_task` a prerequisite of both downstream tasks. After it succeeds, `python_wheel_task` and `refresh_pipeline` run in parallel. This controls job tasks only.

   **Order inside the pipeline:** the `glob` in `playbook_etl.pipeline.yml` loads both transformation files; its file order does not control execution. Lakeflow builds a dataset dependency graph from the reads in the source files. `sample_trips_playbook.py` reads `samples.nyctaxi.trips`, and `sample_zones_playbook.py` reads the pipeline dataset `sample_trips_playbook`, so Lakeflow computes the trips view before the zones aggregate. Datasets without a dependency may run in parallel.

2. From the bundle repository root, prepare local configuration using the checked-in template:
   ```bash
   if [ ! -f .env ]; then cp .env.example .env; fi
   # Edit .env: set BUNDLE_VAR_catalog and BUNDLE_VAR_schema to your real identifiers.
   databricks auth switch --profile course
   set -a
   source .env
   set +a
   databricks bundle validate --target dev
   ```
   Set both values to an existing writable catalog and schema, using letters, digits, and underscores, starting with a letter or underscore. The schema must already exist. `.env` is ignored by Git and should contain no credentials; the Databricks CLI profile handles authentication. Bash users running only Go Task commands can omit `source .env` because the Databricks tasks load it automatically. Keep `source .env` when calling the Databricks CLI directly or using the shell variables in the parameter example below. In PowerShell, use `task validate` after editing `.env`.
3. Continue only after `bundle validate` succeeds and its output has no unresolved errors. Deploy and run only the dev target:
   ```bash
   databricks bundle deploy --target dev
   databricks bundle run --target dev sample_job
   ```
   Wait for the command to return a run URL or ID.

   The Go Task equivalents are:
   ```bash
   task deploy-dev
   task run-job -- sample_job
   ```

   To pass explicit job parameters for one run, put `--params` before the job key. These Bash examples use the same values loaded from `.env`:
   ```bash
   databricks bundle run --target dev --params "catalog=$BUNDLE_VAR_catalog,schema=$BUNDLE_VAR_schema" sample_job
   task run-job -- --params "catalog=$BUNDLE_VAR_catalog,schema=$BUNDLE_VAR_schema" sample_job
   ```
4. Open the run URL in the workspace UI. Inspect task status, dependency graph, compute, parameters, logs, and output. Confirm the run succeeded. Record the run and task IDs in the UI; use `<job-run-id>` and `<task-run-id>` in saved notes. In the [notebook task](../../src/sample_notebook.py) output, confirm the configured catalog and schema and inspect the Spark preview.
5. In **Jobs & Pipelines**, find the deployed job whose name starts with `[dev` and ends with `sample_job`; the middle part is your workspace user short name, so do not search for the angle-bracket text literally. Compare the displayed name with the `sample_job` resource key.
6. Design a separate three-task ingest → train → evaluate DAG in a Markdown cell. Specify task types, dependencies, and a sensible retry policy; also state what the `dev` target changed.

### How catalog and schema reach the tasks

A job run override of `catalog` or `schema` changes the notebook widgets and wheel arguments for that run. Job-level key-value parameters are pushed to notebook widgets automatically. Keep them in the job-level `parameters` block; do not also define notebook `base_parameters` in the same job. The pipeline task runs the existing pipeline, which publishes to the catalog and schema set when the bundle was deployed. For the lab, use the deployed defaults or pass the same values from `.env` as shown above. To move the whole DAG to another personal schema, update both `BUNDLE_VAR_...` values in `.env`, validate, and redeploy `dev` before running again. A run-time `--params` override alone does not change the pipeline destination. See [job parameter pushdown](https://docs.databricks.com/aws/en/jobs/job-parameters#job-parameter-pushdown), [bundle job parameters](https://docs.databricks.com/aws/en/dev-tools/bundles/job-parameters), and [pipeline destinations](https://docs.databricks.com/aws/en/ldp/target-schema).

### If the pipeline reports `CATALOG_DOES_NOT_EXIST`

If the message names a catalog or schema that does not exist, the deployed pipeline still uses that destination value. Set `BUNDLE_VAR_catalog` and `BUNDLE_VAR_schema` in `.env` to an existing catalog and schema that you can write to, then redeploy before running the job. In PowerShell, run these commands from the repository root:

```powershell
task validate
task deploy-dev
task run-job -- sample_job
```

Do not use `bundle run --params` to change the pipeline destination: those values override the job parameters for that run only. If the error stays after a successful `task deploy-dev`, check that the edited `.env` contains the actual catalog and schema values and that the command is running from this repository.

### How a production target would differ

This bundle defines the personal `dev` target. In `development` mode, the CLI prefixes deployed resource names and pauses the periodic trigger. For a production target, configure the deployment identity, an owner-controlled `workspace.root_path`, the desired trigger state, and permissions explicitly. The following fragment selects the mode. See [bundle deployment modes](https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes).

```yaml
targets:
  prod:
    mode: production
```

## Check your work

The dev job exists and its run completed successfully; the UI run details match the task graph and parameters in the bundle, and the notebook task output shows the configured catalog and schema.

Verify that both downstream tasks began after the notebook prerequisite and that the pipeline published to the catalog and schema you deployed. Identify the first failed step if either graph did not complete and record the observed error class.

## Deliverable

Record `<job-url>`, `<job-run-id>`, `<task-run-id>`, the DAG design, and what the dev target changed in the deployed resource. Keep actual workspace URLs and IDs in the workspace only.

## Cleanup

The expected DAG is `notebook_task` followed by `python_wheel_task` and `refresh_pipeline` in parallel. Within the pipeline, the fares aggregate reads the trips materialized view. Save the job and run evidence before following the [bundle cleanup instructions](../../README.md#run-the-bundle).
