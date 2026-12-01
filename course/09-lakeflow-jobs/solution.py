# Databricks notebook source
# Assignment 09 - Lakeflow Jobs.
# Worked solution: the real bundle job runs src/sample_notebook.py. Job names, URLs and IDs below are placeholders.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 09 — worked solution
# MAGIC
# MAGIC The companion cells with their outputs, the commands that produced the run, then an example deliverable.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
import re

# Two empty text widgets, named like the job-level `catalog` and `schema` parameters that a job pushes to its widgets.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------
# MAGIC %md
# MAGIC Output: none. The widgets `catalog` and `schema` appear at the top of the notebook, both empty.

# COMMAND ----------
# DBTITLE 1,Validate the widget values
# Reads the two widget values without surrounding whitespace.
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
# A simple Unity Catalog identifier: letters, digits and underscores, starting with a letter or underscore.
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# Each failed check stops the notebook with a message that says what to set.
if not catalog or not schema:
    raise ValueError("Set catalog and schema widgets to your pre-created writable Unity Catalog schema.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("catalog and schema must be simple Unity Catalog identifiers (letters, digits, underscores).")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: none with two non-empty simple identifiers; otherwise a `ValueError` with one of the two
# MAGIC messages in the cell above.

# COMMAND ----------
# DBTITLE 1,Exercise 2 — task work: quick aggregate
import random

# Synthetic task input: 1,000 rows, each with an id and a random value from 0 to 100.
data = [(i, random.randint(0, 100)) for i in range(1000)]
df = spark.createDataFrame(data, ["id", "value"])
# The work of this cell: the average of all 1,000 values, shown as one row.
df.agg({"value": "avg"}).show()

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: a one-row table with `avg(value)`, the mean of 1,000 random integers from 0 to 100, so a
# MAGIC different value at each run.

# COMMAND ----------
# MAGIC %md
# MAGIC Commands that produced the run, from the repository root on the `dev` target only:
# MAGIC
# MAGIC ```bash
# MAGIC if [ ! -f .env ]; then cp .env.example .env; fi
# MAGIC # Edit .env: set BUNDLE_VAR_catalog and BUNDLE_VAR_schema to your real identifiers.
# MAGIC databricks auth switch --profile course
# MAGIC set -a
# MAGIC source .env
# MAGIC set +a
# MAGIC databricks bundle validate --target dev
# MAGIC ```
# MAGIC
# MAGIC ```bash
# MAGIC databricks bundle deploy --target dev
# MAGIC databricks bundle run --target dev sample_job
# MAGIC ```
# MAGIC
# MAGIC Go Task or PowerShell: `task validate`, then:
# MAGIC
# MAGIC ```bash
# MAGIC task deploy-dev
# MAGIC task run-job -- sample_job
# MAGIC ```
# MAGIC
# MAGIC One run with explicit parameters — Bash only, with the two `.env` variables set in the shell:
# MAGIC
# MAGIC ```bash
# MAGIC databricks bundle run --target dev --params "catalog=$BUNDLE_VAR_catalog,schema=$BUNDLE_VAR_schema" sample_job
# MAGIC task run-job -- --params "catalog=$BUNDLE_VAR_catalog,schema=$BUNDLE_VAR_schema" sample_job
# MAGIC ```

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative only: take the values from your own run.
# MAGIC
# MAGIC - Job URL: `<job-url>`; **Jobs & Pipelines** lists the job as `[dev <workspace-user-short-name>] sample_job`.
# MAGIC - Run URL: `<run-url>`. Job run ID: `<job-run-id>`. Task run ID: `<task-run-id>`, here the one of `notebook_task`.
# MAGIC - Outcome: the run and its three tasks succeeded; the wheel task and the pipeline task started once
# MAGIC   `notebook_task` had succeeded.
# MAGIC - DAG design and the `dev` change: the example answers below.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Example task table
# MAGIC
# MAGIC | Task key | Task type | Parameters | Compute | Depends on |
# MAGIC |---|---|---|---|---|
# MAGIC | `notebook_task` | `notebook_task` | Job-level `catalog`, `schema` to its widgets | Not set in the YAML | None |
# MAGIC | `python_wheel_task` | `python_wheel_task` | `--catalog`, `--schema` from the job parameters | Environment `default` | `notebook_task` |
# MAGIC | `refresh_pipeline` | `pipeline_task` | None | Pipeline with `serverless: true` | `notebook_task` |

# COMMAND ----------
# MAGIC %md
# MAGIC ### Example graphs
# MAGIC
# MAGIC - Job task graph: `notebook_task`, then `python_wheel_task` and `refresh_pipeline` running at the same time.
# MAGIC - Dataset graph: `samples.nyctaxi.trips` → `sample_trips_playbook` → `sample_zones_playbook`.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Example DAG design
# MAGIC
# MAGIC - Task types: `ingest` as a notebook task, `train` as a Python wheel task, `evaluate` as a notebook task.
# MAGIC - Dependencies: `train` after `ingest`, `evaluate` after `train`.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Example retry policy and dev change
# MAGIC
# MAGIC - Retried: a transient failure of the compute or of the network, but only if the same input can serve the rerun.
# MAGIC - Writes: keyed by the run identifier, so a rerun duplicates no rows or candidates.
# MAGIC - Not retried: a missing grant or a wrong destination; both are corrected in the configuration.
# MAGIC - Notifications: sent on every final failure.
# MAGIC - `dev`: deployed as `[dev <workspace-user-short-name>] sample_job` instead of `sample_job`, with the periodic
# MAGIC   trigger paused: it runs only when started by hand.
