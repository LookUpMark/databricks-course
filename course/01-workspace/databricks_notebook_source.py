# Databricks notebook source
# Assignment 01 - Workspace & Notebooks.
# Lesson + exercise + deliverable for the Databricks ML Engineer playbook.
# Run on supported Databricks notebook compute. Use the Workspace UI if file listing is unavailable.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 01 — Workspace & Notebooks
# MAGIC
# MAGIC **Goal**: get comfortable with the Databricks Workspace, notebook source
# MAGIC format, widgets and dbutils.
# MAGIC
# MAGIC Read the lesson cells, run the exercise cells, and complete the deliverable
# MAGIC at the bottom.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Locate and identify a notebook in the Workspace and explain where its cells run.
# MAGIC - Distinguish source, runtime, governed data, and job parameters.
# MAGIC - Reproduce a simple parameterized run and collect evidence that can be shared.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Import this source as a notebook into your own Workspace folder. Choose available compute and open the compute selector so you can record the runtime or environment version. You will need Workspace browser access for the path comparison and can use it if programmatic listing is unavailable.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Follow a notebook from source to execution
# MAGIC
# MAGIC A notebook source export is a text representation of cells. The `# Databricks notebook source` header identifies the format, `# COMMAND ----------` marks a cell boundary, and `# MAGIC %md` marks a Markdown cell in a Python source export. These comments have meaning for Databricks import. Running the file as plain Python does not reproduce the notebook experience or create the Spark session and widgets used here.
# MAGIC
# MAGIC Keep the versioned source and the attached environment together in your run notes. The file captures the code and cell order. The selected compute determines which Python packages, Spark behavior, and notebook APIs the code can use. Publishing a change to source control does not rerun an interactive session, and editing a variable in a session does not update the source file.
# MAGIC
# MAGIC Notebook cells share execution state within an interactive session. For instance, the listing cell assigns `username` and the widget read assigns `name`. Running a later cell successfully after a prior run can depend on variables you created earlier. When handing off a notebook, read it top to bottom and identify cells that set up state before cells that consume it. A top-to-bottom run on fresh compute is a stronger reproducibility check than rerunning the last cell.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Trace the input from the widget to the result
# MAGIC
# MAGIC A widget defines a named input. The first widget cell creates `name` with `Learner` as its default and the following cell calls `dbutils.widgets.get("name")` at execution time. Enter two different values and rerun the reader after each change. The two greetings demonstrate that the output depends on the argument and that the notebook source can stay the same between runs.
# MAGIC
# MAGIC Use the same input name in a Lakeflow Jobs task when this pattern is automated. A job task resolves its own configured parameters and starts with its own execution context. For meaningful inputs such as a destination schema, validate the value before starting work and report which target the run selected. In this exercise the value is merely displayed; pick a synthetic value you can safely include in evidence.
# MAGIC
# MAGIC Choose a notebook composition mechanism based on the contract you need.
# MAGIC
# MAGIC | Mechanism | What the caller gets | Example decision |
# MAGIC |---|---|---|
# MAGIC | `%run` | Definitions from the referenced notebook evaluated in the calling context | Load a small set of shared helpers in an interactive lab. |
# MAGIC | `dbutils.notebook.run` | A nested execution with input arguments and a returned exit string | Run a parameterized notebook and consume a short completion result. |
# MAGIC | Lakeflow Jobs tasks | A stored graph with task settings and observable runs | Schedule several dependent notebooks with task-level run history. |
# MAGIC
# MAGIC For shared production code, a source module can make dependencies explicit as imports. A job task can call the module or notebook that contains the entry point. Topic 09 uses that separation to make job configuration and task logic individually inspectable.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Diagnose paths and environment differences
# MAGIC
# MAGIC The workspace breadcrumb is evidence of where the notebook lives. The runtime output identifies the version of Spark and Python processes that answered the commands. Use both observations because a correct breadcrumb says nothing about whether compute ran a cell. On classic compute record the Databricks Runtime version shown in the selector. On serverless record the environment version. Keep both separate from the printed language and Spark versions.
# MAGIC
# MAGIC The listing cell uses `Path("/Workspace/Users")` and looks up the current identity with Spark SQL. A file listing failure can reflect support or permissions for that path on the attached compute. If the runtime query succeeds and only the listing fails, the Workspace UI path is the useful fallback. If the runtime query itself cannot execute, resolve compute attachment before comparing paths.
# MAGIC
# MAGIC A workspace file path is suitable for source files. A Unity Catalog Volume is a separate choice for file data. The local working directory of a Python process can change with the execution environment, so avoid using an incidental relative path as a long-lived data address. In the next topic you will use a fully qualified Volume path to make the data location explicit.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. In **Workspace → Users**, open your notebook and use **Copy > Path** on its menu. Keep the actual value in the workspace.
# MAGIC 2. Select your compute, run **Exercise 1** and record the compute, Spark, and Python versions separately. Run **Exercise 2** to inspect whether this compute can list your workspace files.
# MAGIC 3. Run the widget creation and reading cells. Set `name` to `Ada` and then `Lin` in the widget panel, rerunning the reader each time. Write down which cell reads the value and which one defines it.
# MAGIC 4. Read the notebook composition examples and run the notebook path cell. Compare its result with the UI path. If the notebook context method is unavailable, the UI path is sufficient.
# MAGIC 5. Write one sentence explaining what you would need to configure to reproduce the greeting in a job. Record your evidence in the final Markdown cell.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Lesson — what you need to know
# MAGIC
# MAGIC - You can open notebooks from workspace folders, including your user folder and Git folders.
# MAGIC - This file is a **`.py` Databricks notebook source**: the first line
# MAGIC   `# Databricks notebook source` marks the format, `# COMMAND ----------`
# MAGIC   separates cells, `# MAGIC %md` marks markdown.
# MAGIC - `dbutils` is the notebook toolbox: widgets (parameters), fs (files),
# MAGIC   secrets (credentials), notebook (workflow helpers).
# MAGIC - Widgets let the same notebook run interactively **and** as a job task
# MAGIC   with parameters (see `resources/sample_job.job.yml`).

# COMMAND ----------
# MAGIC %md
# MAGIC ### Workspace, compute, and data are different layers
# MAGIC
# MAGIC | Layer | Example in this lab |
# MAGIC |---|---|
# MAGIC | Workspace | Notebook and folders: code, collaboration, and workspace paths. |
# MAGIC | Compute | The attached runtime that executes Spark and Python cells. Jobs use their configured task compute and run identity. |
# MAGIC | Data | Unity Catalog tables and Volumes; this introductory lab creates no data object. |
# MAGIC | Parameters | Widgets supply values to an interactive run or job task; Python variables are execution state, not durable job parameters. |
# MAGIC
# MAGIC A /Workspace/... path identifies a notebook or file. A /Volumes/... path addresses
# MAGIC governed files. They are not interchangeable. %run evaluates a notebook in the current
# MAGIC context; dbutils.notebook.run creates a nested execution with its own arguments and exit value.

# COMMAND ----------
# DBTITLE 1,Exercise 1 — inspect the runtime
import sys

print(f"Spark version: {spark.version}")
print(f"Python: {sys.version.split()[0]}")

# COMMAND ----------
# DBTITLE 1,Exercise 2 — explore Workspace files
from pathlib import Path

username = spark.sql("SELECT current_user()").first()[0]
try:
    print([item.name for item in sorted((Path("/Workspace/Users") / username).iterdir())[:10]])
except OSError:
    print("Workspace files unavailable from Python. Open the Workspace UI instead.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exercise 3 — widgets
# MAGIC
# MAGIC Create a widget `name`, read it and print a greeting. Change the widget
# MAGIC value from the widget panel at the top of the notebook and re-run.

# COMMAND ----------
dbutils.widgets.text("name", defaultValue="Learner")
# COMMAND ----------

name = dbutils.widgets.get("name")
print(f"Hello, {name}! Widgets are the standard way to parameterize notebooks.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Exercise 4 — `%run` and `dbutils.notebook`
# MAGIC
# MAGIC `%run <path>` inlines another notebook (shared setup, functions).
# MAGIC `dbutils.notebook.run("<path>", timeout)` launches it as a *nested job run*
# MAGIC and returns its exit value. In a sentence below, state when you would pick
# MAGIC one over the other.
# MAGIC
# MAGIC **Your answer**: (write here)

# COMMAND ----------
# DBTITLE 1,Exercise 5 — find this notebook's own path
# In a job run the path is available through the task context.
try:
    ctx = dbutils.notebook.entry_point.getDbutils().notebook().getContext()
    print(f"Notebook path: {ctx.notebookPath().get()}")
except Exception:  # noqa: BLE001 - notebook context varies by compute
    print("In Workspace, right-click the notebook and choose Copy > Path.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Explain which observation comes from source, which comes from the attached compute, and which comes from the widget. Confirm that the two greeting outputs use different values and that your recorded path contains `<workspace-user>`.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a markdown cell below (use `# MAGIC %md`) with:
# MAGIC
# MAGIC 1. This notebook's workspace path with the user portion replaced by `<workspace-user>`.
# MAGIC 2. The compute type and its version (Databricks Runtime for classic compute, environment version for serverless). Record Spark and Python versions separately.
# MAGIC 3. One difference between interactive attach and job execution.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Detach from your interactive compute if you no longer need it. Keep the notebook if you want to use its parameter pattern in topic 09.
