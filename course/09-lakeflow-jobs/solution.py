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
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a markdown cell with: `<job-url>`, `<job-run-id>`, and `<task-run-id>` placeholders,
# MAGIC the DAG
# MAGIC design paragraph (ingest → train → evaluate: task types, dependencies,
# MAGIC chosen retry policy), and what the dev configuration changes compared with a hypothetical production deployment.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Worked deliverable (example)
# MAGIC
# MAGIC Job link: `<job-url>` and run link: `<run-url>` are redacted examples. Keep actual workspace URLs and IDs in the workspace only. The DAG in this bundle is notebook → (`python_wheel_task` and `refresh_pipeline` in parallel). A separate ingest → train → evaluate design could use a notebook ingest task, Python wheel training task, and notebook evaluation task with explicit dependencies and a chosen retry policy for transient failures.
# MAGIC
# MAGIC The `dev` target prefixes resource names and pauses the periodic trigger. For production, I would explicitly configure the deployment path, identity, and trigger state. After saving the evidence, clean up your personal dev bundle according to the lesson.
