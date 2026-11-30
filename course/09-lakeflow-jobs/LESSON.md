# Assignment 09 — Lakeflow Jobs

## Before you start
Open the [companion notebook](databricks_notebook_source.py), follow the [bundle setup](../../README.md#run-the-bundle), and use an existing [personal Unity Catalog schema](../02-unity-catalog/LESSON.md). From the repository root, review the [job YAML](../../resources/sample_job.job.yml) and the [pipeline YAML](../../resources/playbook_etl.pipeline.yml). This walkthrough deploys and runs only the `dev` target.

The pipeline's run-as identity needs `USE CATALOG`, `USE SCHEMA`, and `CREATE MATERIALIZED VIEW` on the destination. It also needs `SELECT` on `samples.nyctaxi.trips` and usage privileges on the source catalog and schema. The job's identity needs usage privileges on the destination and read access to the same sample table for the wheel task. See [pipeline permissions](https://docs.databricks.com/aws/en/ldp/privileges) and [Unity Catalog requirements for pipelines](https://docs.databricks.com/aws/en/ldp/unity-catalog#requirements).

## Walkthrough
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

If the message names `your_writable_catalog`, the deployed pipeline still has that placeholder as its destination. Set `BUNDLE_VAR_catalog` and `BUNDLE_VAR_schema` in `.env` to an existing catalog and schema that you can write to, then redeploy before running the job. In PowerShell, run these commands from the repository root:

```powershell
task validate
task deploy-dev
task run-job -- sample_job
```

Do not use `bundle run --params` to change the pipeline destination: those values override the job parameters for that run only. If the error still names the placeholder after a successful `task deploy-dev`, check that the edited `.env` contains the actual catalog and schema values and that the command is running from this repository.

## How a production target would differ

This bundle defines the personal `dev` target. In `development` mode, the CLI prefixes deployed resource names and pauses the periodic trigger. For a production target, configure the deployment identity, an owner-controlled `workspace.root_path`, the desired trigger state, and permissions explicitly. The following fragment selects the mode. See [bundle deployment modes](https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes).

```yaml
targets:
  prod:
    mode: production
```

## Check your work
The dev job exists and its run completed successfully; the UI run details match the task graph and parameters in the bundle, and the notebook task output shows the configured catalog and schema.

## Deliverable
Record `<job-url>`, `<job-run-id>`, `<task-run-id>`, the DAG design, and what the dev target changed in the deployed resource. Keep actual workspace URLs and IDs in the workspace only.

## Worked solution
See [solution.py](solution.py) for a complete example with a redacted deliverable. Keep actual workspace URLs and IDs in the workspace only.

## Access, expected result, and cleanup
The deploying identity needs permission to create and run jobs and pipelines on serverless compute in the selected workspace. The expected DAG is `notebook_task` followed by `python_wheel_task` and `refresh_pipeline` in parallel. Within the pipeline, the fares aggregate reads the trips materialized view. Save the job and run evidence before following the [bundle cleanup instructions](../../README.md#run-the-bundle).
