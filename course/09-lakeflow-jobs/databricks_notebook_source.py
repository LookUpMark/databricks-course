# Databricks notebook source
# Assignment 09 - Lakeflow Jobs.
# Companion lesson notebook; the real bundle job runs src/sample_notebook.py.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 09 — Lakeflow Jobs
# MAGIC
# MAGIC **Goal**: experience running as a job task and understand orchestration.
# MAGIC
# MAGIC You can run this interactively too, but the deliverable is a **job run**:
# MAGIC `databricks bundle deploy --target dev` then
# MAGIC `databricks bundle run --target dev sample_job`.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Read a Lakeflow Jobs task graph and the separate dataset graph inside its pipeline.
# MAGIC - Trace configuration from a bundle target to a deployed resource and individual run.
# MAGIC - Inspect run evidence and design dependencies and retries for a production workflow.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Use the repository root in a local terminal and the approved `course` CLI profile. Set `BUNDLE_VAR_catalog` and `BUNDLE_VAR_schema` in `.env` to the topic 02 scratch namespace. Read the job and pipeline YAML and ensure you have permissions to deploy and run the `dev` target. This companion notebook runs its own preview.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Read the two dependency graphs
# MAGIC
# MAGIC A job is a definition, and each invocation creates a run with task-level results. The course job starts with `notebook_task`. Both `python_wheel_task` and `refresh_pipeline` depend on it. They can run in parallel after the prerequisite succeeds. The task types describe distinct execution entry points: a notebook path, a wheel package entry point, and a deployed pipeline ID.
# MAGIC
# MAGIC Inside the pipeline, Lakeflow resolves dependencies from reads between datasets. It can execute independent datasets in parallel. In the example the fares-by-zone aggregate reads `sample_trips_playbook`. The configured glob selects which source files to load. File order does not determine the execution graph. The definition of the downstream read is what establishes the dataset dependency.
# MAGIC
# MAGIC When a job fails, identify the first failed task and distinguish downstream tasks that did not start. If the pipeline task fails, inspect the pipeline update and the dataset graph to locate the first failing transformation or destination operation. For example, a missing catalog in the pipeline configuration requires checking its deployed destination. Rerunning the upstream notebook with another widget value does not update that pipeline.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Track configuration across deployment and execution
# MAGIC
# MAGIC Bundle variables are resolved for a target when the definition is validated and deployed. Here they set the pipeline's destination and provide defaults for job parameters. The `dev` target creates a personal resource namespace and development configuration. The YAML key `sample_job` selects the job within the bundle; the displayed name can have a development prefix.
# MAGIC
# MAGIC | Configuration | When it is resolved | Where to check |
# MAGIC |---|---|---|
# MAGIC | CLI profile and `--target dev` | When selecting the workspace and bundle target | CLI output and the deployed development resource. |
# MAGIC | `BUNDLE_VAR_catalog` and `BUNDLE_VAR_schema` | When building deployed configuration | `.env`, validation output and pipeline destination settings. |
# MAGIC | Job catalog/schema overrides | At job run time | Run parameters, notebook widgets and wheel arguments. |
# MAGIC | Pipeline target catalog/schema | When deploying the pipeline definition | Pipeline settings and update output. |
# MAGIC
# MAGIC Use the same catalog and schema in the bundle and job parameters for this lab. If you change the destination, update the bundle variables and redeploy. Verify the destination before starting a fresh run. The job and pipeline operations also depend on their run identities and grants. Confirm access to the sample source and creation access on the specific destination for those identities.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Design retries, validation and release ownership
# MAGIC
# MAGIC Sketch an ingest → train → evaluate job with one contract per task. Ingest publishes a known data snapshot or version. Train reads that version and produces a model and run identifier. Evaluate reads the model and reports whether a predefined metric passes. Choose how to communicate these small identifiers between tasks and store the data and artifacts in governed locations.
# MAGIC
# MAGIC Retry a transient compute or network failure when rerunning the task can safely reuse its input. Decide what to do when a write may have succeeded before an error was reported. An ingest that appends duplicate rows and a training task that registers duplicate candidates are examples requiring idempotent writes or unique run keys. A denied grant or invalid destination generally requires a configuration correction rather than repeated execution. Make retries and failure notifications explicit in your design.
# MAGIC
# MAGIC Before deploying a production target, identify its deployment and run identities, root path, cluster or serverless settings, triggers and permissions. Review the resolved target, run a representative dev job and inspect all three task outputs. A successful deployment creates or updates definitions. A successful run demonstrates that the task graph executed under those settings.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. In the repo, read `resources/sample_job.job.yml` and `resources/playbook_etl.pipeline.yml`. Draw the two task dependencies and the pipeline dataset dependency.
# MAGIC 2. In your local terminal, load the `.env` variables with the real scratch identifiers, select the `course` profile, and run `databricks bundle validate --target dev`.
# MAGIC 3. Run `databricks bundle deploy --target dev` followed by `databricks bundle run --target dev sample_job`. Open the returned run URL and inspect **Jobs & Pipelines**.
# MAGIC 4. Compare the notebook task parameters with the wheel arguments and the pipeline destination. Record the three task outcomes separately and inspect the pipeline update output.
# MAGIC 5. Sketch the ingest, train and evaluate DAG and record one retry condition, one non-retryable configuration problem, and the intended result of each task.

# COMMAND ----------
import re

dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set catalog and schema widgets to your pre-created writable Unity Catalog schema.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("catalog and schema must be simple Unity Catalog identifiers (letters, digits, underscores).")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Companion and deployed sample
# MAGIC
# MAGIC This companion notebook is for reading the lesson and recording the exercise.
# MAGIC The bundle's real `sample_job` runs `src/sample_notebook.py`; job-level
# MAGIC `catalog` and `schema` parameters are pushed to its widgets automatically.
# MAGIC Verify the job and task run IDs in the workspace UI; use redacted placeholders in saved notes.

# COMMAND ----------
# DBTITLE 1,Exercise 2 — task work: quick aggregate
import random

data = [(i, random.randint(0, 100)) for i in range(1000)]
df = spark.createDataFrame(data, ["id", "value"])
df.agg({"value": "avg"}).show()

# COMMAND ----------
# MAGIC %md
# MAGIC ## Exercise 3-4 — deploy & run the bundle job (from your terminal)
# MAGIC
# MAGIC ```bash
# MAGIC if [ ! -f .env ]; then cp .env.example .env; fi
# MAGIC # Edit .env and set BUNDLE_VAR_catalog and BUNDLE_VAR_schema to your real identifiers.
# MAGIC databricks auth switch --profile course
# MAGIC set -a; source .env; set +a
# MAGIC databricks bundle validate --target dev
# MAGIC databricks bundle deploy --target dev
# MAGIC databricks bundle run --target dev sample_job
# MAGIC # Go Task equivalents (Task loads .env automatically):
# MAGIC task validate
# MAGIC task deploy-dev
# MAGIC task run-job -- sample_job
# MAGIC # One-run parameter override (use instead of the default run above):
# MAGIC databricks bundle run --target dev --params "catalog=$BUNDLE_VAR_catalog,schema=$BUNDLE_VAR_schema" sample_job
# MAGIC # Equivalent Go Task wrapper:
# MAGIC task run-job -- --params "catalog=$BUNDLE_VAR_catalog,schema=$BUNDLE_VAR_schema" sample_job
# MAGIC ```
# MAGIC Observe: job-level parameters (`catalog`, `schema`), their values in the
# MAGIC deployed sample notebook output, and the dev-prefixed job name. The YAML
# MAGIC has no explicit retry policy. Choose one for your design exercise. Development mode prefixes
# MAGIC resource names and pauses the periodic trigger. A production target would explicitly configure
# MAGIC its deployment path, identity, and trigger state.
# MAGIC
# MAGIC Keep the deployed `catalog` and `schema` values for the run. A run override affects the notebook
# MAGIC and wheel. The pipeline uses the catalog and schema from deployment. Change the bundle variables
# MAGIC in `.env` and redeploy `dev` to change the destination for the whole DAG.
# MAGIC

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Verify that both downstream tasks began after the notebook prerequisite and that the pipeline published to the catalog and schema you deployed. Identify the first failed step if either graph did not complete and record the observed error class.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a markdown cell with: `<job-url>`, `<job-run-id>`, and `<task-run-id>` placeholders,
# MAGIC the DAG
# MAGIC design paragraph (ingest → train → evaluate: task types, dependencies,
# MAGIC chosen retry policy), and what the dev configuration changes compared with a hypothetical production deployment.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Save the job and task run evidence. Keep the dev bundle for topic 10. Follow the repository bundle cleanup instructions when both topics are complete and you no longer need your development resources.
