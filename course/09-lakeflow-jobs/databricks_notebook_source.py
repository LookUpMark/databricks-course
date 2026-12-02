# Databricks notebook source
# Assignment 09 — Lakeflow Jobs.
# Companion notebook: the theory is in LESSON.md, and the real bundle job runs src/sample_notebook.py.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 09 — Lakeflow Jobs
# MAGIC
# MAGIC Deploy the course bundle to the `dev` target, run `sample_job`, read the evidence of its run, then design an
# MAGIC ingest → train → evaluate DAG.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Environment: a local terminal at the repository root, the authenticated `course` Databricks CLI profile (setup:
# MAGIC the repository README, section "Run the bundle"), an existing writable catalog and schema (topic 02), and permission to
# MAGIC deploy and run the `dev` target.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Read the job and pipeline YAML
# MAGIC
# MAGIC 1. Open `resources/sample_job.job.yml` and `resources/playbook_etl.pipeline.yml`.
# MAGIC 2. Fill in one row per task in the table.
# MAGIC 3. Note the job key `sample_job`; the job YAML declares no retry policy.
# MAGIC
# MAGIC | Task key | Task type | Parameters | Compute | Depends on |
# MAGIC |---|---|---|---|---|
# MAGIC | `notebook_task` | | | | |
# MAGIC | `python_wheel_task` | | | | |
# MAGIC | `refresh_pipeline` | | | | |

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Draw the two dependency graphs
# MAGIC
# MAGIC Draw the graph of the job tasks and the graph of the pipeline datasets. For datasets,
# MAGIC follow the `glob` of the pipeline YAML to the source files and their reads.
# MAGIC
# MAGIC - Job task graph: **Your answer:**
# MAGIC - Pipeline dataset graph: **Your answer:**
# MAGIC
# MAGIC Check: LESSON.md, section "Read the two dependency graphs".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — Run the companion cells of this notebook
# MAGIC
# MAGIC The deployed job runs `src/sample_notebook.py`, not this notebook. Run these cells once, interactively, to
# MAGIC preview its two inputs and a small piece of task work.
# MAGIC
# MAGIC 1. Attach compute you can use, then run **Create the catalog and schema widgets**.
# MAGIC 2. Type into both widgets the catalog and schema you will put in `.env` (Step 4), then run **Validate the
# MAGIC    widget values**: no output means both are non-empty simple identifiers.
# MAGIC 3. Run **Exercise 1 — task work: quick aggregate** and read the average it prints.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
import re

# Two empty text widgets, named like the job-level `catalog` and `schema` parameters that a job pushes to its widgets.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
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
# DBTITLE 1,Exercise 1 — task work: quick aggregate
import random

# Synthetic task input: 1,000 rows, each with an id and a random value from 0 to 100.
data = [(i, random.randint(0, 100)) for i in range(1000)]
df = spark.createDataFrame(data, ["id", "value"])
# The work of this cell: the average of all 1,000 values, shown as one row.
df.agg({"value": "avg"}).show()

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Create `.env` and validate the dev target
# MAGIC
# MAGIC In a local Bash terminal at the repository root:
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
# MAGIC - Run the first line, then edit `.env`: uncomment and set both `BUNDLE_VAR_...` values to an existing catalog
# MAGIC   and schema you can write to. Simple identifiers only: letters, digits, underscores, not starting with a digit.
# MAGIC - Run the remaining lines (profile, export, validate). Fix every error reported before going on.
# MAGIC - No credentials in `.env`: the CLI profile handles authentication.
# MAGIC
# MAGIC Go Task and PowerShell: `task validate` loads `.env` itself and replaces the export and validate lines.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Deploy and run the dev target
# MAGIC
# MAGIC Deploy and run nothing but the `dev` target, and only once Step 4 passed:
# MAGIC
# MAGIC ```bash
# MAGIC databricks bundle deploy --target dev
# MAGIC databricks bundle run --target dev sample_job
# MAGIC ```
# MAGIC
# MAGIC Go Task equivalents; PowerShell uses the same two commands:
# MAGIC
# MAGIC ```bash
# MAGIC task deploy-dev
# MAGIC task run-job -- sample_job
# MAGIC ```
# MAGIC
# MAGIC Wait until the command prints a run URL or ID, and open it in Step 7. Before another run, confirm the
# MAGIC destination: the two `.env` values and the pipeline settings.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Optional: pass job parameters for one run
# MAGIC
# MAGIC To try the override, run once with `--params` and both values placed before the job key. Bash only, with the
# MAGIC two variables from `.env` set in the shell:
# MAGIC
# MAGIC ```bash
# MAGIC databricks bundle run --target dev --params "catalog=$BUNDLE_VAR_catalog,schema=$BUNDLE_VAR_schema" sample_job
# MAGIC task run-job -- --params "catalog=$BUNDLE_VAR_catalog,schema=$BUNDLE_VAR_schema" sample_job
# MAGIC ```
# MAGIC
# MAGIC That run alone uses them: the notebook widgets and the wheel arguments take these two values. Never use it to
# MAGIC move the pipeline destination: for the whole DAG, edit the two values in `.env`, then validate and redeploy `dev`.
# MAGIC
# MAGIC Details: LESSON.md, section "How catalog and schema reach the tasks".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 7 — Inspect the run in the workspace UI
# MAGIC
# MAGIC 1. Open the run URL that the command printed.
# MAGIC 2. For each of the three tasks, note its status and open its compute, parameters, logs and output; then read
# MAGIC    the dependency graph of the run.
# MAGIC 3. Confirm that the run succeeded, that its graph and parameters match the bundle, and that both downstream
# MAGIC    tasks began after `notebook_task`.
# MAGIC 4. Open the notebook task output: which catalog and schema did it use, and what does its Spark preview show?

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 8 — Compare the destinations and record the IDs
# MAGIC
# MAGIC 1. Compare the catalog and schema used by the notebook task parameters, the wheel arguments and the pipeline
# MAGIC    destination; confirm that the pipeline published to the catalog and schema you deployed.
# MAGIC 2. Take the job run ID and one task run ID from the UI. In saved notes, write `<job-run-id>` and `<task-run-id>`
# MAGIC    instead.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 9 — If a task or the pipeline failed
# MAGIC
# MAGIC 1. If a graph did not complete, record the first failed step and its error class; for the pipeline, open its
# MAGIC    update and dataset graph.
# MAGIC 2. Pipeline error naming the destination catalog or schema: put real values into `.env`, redeploy `dev` (Step 5) and run
# MAGIC    again; never fix it with `--params`. If the error stays, check that `.env` holds those values and that you
# MAGIC    run from this repository.
# MAGIC
# MAGIC Details: LESSON.md, section "If the pipeline reports `CATALOG_DOES_NOT_EXIST`".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 10 — Find the deployed job and compare its name with the key
# MAGIC
# MAGIC 1. In **Jobs & Pipelines**, find the job displayed as `[dev <workspace-user-short-name>] sample_job`: its name
# MAGIC    starts with `[dev` and ends with `sample_job`.
# MAGIC 2. The placeholder is your workspace user short name: never search for the angle-bracket text literally.
# MAGIC 3. Set the displayed name against the resource key `sample_job` (Step 1) and note the difference.
# MAGIC 4. Copy the address of the job page as `<job-url>`.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 11 — Design an ingest → train → evaluate DAG
# MAGIC
# MAGIC In a Markdown cell below, design a separate DAG with the three tasks `ingest`, `train` and `evaluate`.
# MAGIC Complete each line:
# MAGIC
# MAGIC - Task types and dependencies: **Your answer:**
# MAGIC - Retry policy: what is retried, what needs a configuration fix instead, and the failure notifications:
# MAGIC   **Your answer:**
# MAGIC - What the `dev` target changed in the deployed resource: **Your answer:**
# MAGIC
# MAGIC Contracts and retries: LESSON.md, section "Design retries, validation and release ownership".
# MAGIC The `dev` difference: section "How a production target would differ".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a Markdown cell below and record:
# MAGIC
# MAGIC - `<job-url>`, `<job-run-id>` and `<task-run-id>`.
# MAGIC - Your DAG design from Step 11: task types, dependencies, retry policy.
# MAGIC - What the `dev` target changed in the deployed resource.
# MAGIC
# MAGIC Saved notes carry placeholders only: real URLs and IDs never leave the workspace.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Save the job and run evidence first, and keep the dev bundle: topic 10 reuses it. Follow the bundle cleanup
# MAGIC instructions in the repository README, section "Run the bundle", once both topics are complete and you no longer need your
# MAGIC development resources.
