# Databricks notebook source
# Assignment 01 — Workspace & Notebooks.
# Exercise + deliverable for the Databricks ML Engineer playbook. The lesson is in LESSON.md.
# Run on supported Databricks notebook compute. Use the Workspace UI if file listing is unavailable.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 01 — Workspace & Notebooks
# MAGIC
# MAGIC Run five short exercises on notebook paths, compute, widgets and `%run`, and collect the evidence listed under Deliverable.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Environment: listing workspace files from Python needs Databricks Runtime 16.2 or newer, or serverless environment 2 or newer; without it, use the Workspace browser.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Copy the notebook path from the Workspace browser
# MAGIC
# MAGIC Find where this notebook lives: its path is the first item of the Deliverable.
# MAGIC
# MAGIC 1. Open **Workspace** in the Workspace browser, then **Users** and your user folder, and find this notebook.
# MAGIC 2. Right-click the notebook, then **Copy > Path**.
# MAGIC 3. Leave the real path in the workspace UI; in your notes, write `/Workspace/Users/<workspace-user>/...` instead.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Attach compute and inspect the runtime
# MAGIC
# MAGIC 1. In the compute selector, pick compute you are allowed to use and wait until it is attached.
# MAGIC 2. Run **Exercise 1 — inspect the runtime**: it prints the Spark version and the Python version.
# MAGIC
# MAGIC Write down four separate values: the compute type and the version shown in its selector (Databricks Runtime version, or serverless environment version), then the printed Spark and Python versions.

# COMMAND ----------
# DBTITLE 1,Exercise 1 — inspect the runtime
import sys

print(f"Spark version: {spark.version}")
print(f"Python: {sys.version.split()[0]}")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — List your user folder from Python
# MAGIC
# MAGIC Run **Exercise 2 — explore Workspace files**: it prints the first ten entries of your user folder, or a fallback line.
# MAGIC
# MAGIC If the listing fails, record only the error class or feature limitation, and take the path from the UI instead:
# MAGIC
# MAGIC 1. Click **Workspace** in the left sidebar.
# MAGIC 2. Open **Users**, then your user folder.
# MAGIC 3. Right-click the notebook, then **Copy > Path**.
# MAGIC
# MAGIC Why listings fail: LESSON.md, section "Diagnose paths and environment differences".

# COMMAND ----------
# DBTITLE 1,Exercise 2 — explore Workspace files
from pathlib import Path

# The current identity from Spark SQL names the user folder to list under /Workspace/Users.
username = spark.sql("SELECT current_user()").first()[0]
try:
    print([item.name for item in sorted((Path("/Workspace/Users") / username).iterdir())[:10]])
except OSError:
    # The listing can fail for missing support or missing permission on the attached compute.
    print("Workspace files unavailable from Python. Open the Workspace UI instead.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Create a widget and read it
# MAGIC
# MAGIC 1. Run **Exercise 3 — widgets**: it creates the text widget `name`, default `Learner`.
# MAGIC 2. Run the greeting cell below it, then type another value (for example `Ada`) in the widget panel at the top of the notebook and run it again.
# MAGIC 3. Change the value once more (for example `Lin`) and run it again: the new greeting shows that the value is read each time the cell runs.
# MAGIC
# MAGIC Use a synthetic value that is safe to keep in your evidence. A job declaring parameters for its notebook task: `resources/sample_job.job.yml`.

# COMMAND ----------
# DBTITLE 1,Exercise 3 — widgets
# Creates the text widget `name`; a job task can pass its own value for the same name.
dbutils.widgets.text("name", defaultValue="Learner")
# COMMAND ----------
# DBTITLE 1,Read the widget and print the greeting
name = dbutils.widgets.get("name")
print(f"Hello, {name}! Widgets are the standard way to parameterize notebooks.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Exercise 4 — Compare `%run` with `dbutils.notebook.run`
# MAGIC
# MAGIC Write one sentence each on when you would pick `%run <path>` and when `dbutils.notebook.run("<path>", timeout)`.
# MAGIC What each mechanism gives the caller: LESSON.md, section "Trace the input from the widget to the result".
# MAGIC
# MAGIC **Your answer:**

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Print the notebook path and compare it
# MAGIC
# MAGIC 1. Run **Exercise 5 — find this notebook's own path**.
# MAGIC 2. Compare the printed path with the workspace breadcrumb and note whether they differ. Do not save the real path in shared notes.
# MAGIC
# MAGIC Details: LESSON.md, section "Diagnose paths and environment differences".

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
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a Markdown cell below this one and record:
# MAGIC
# MAGIC - The notebook path with the user part replaced by `<workspace-user>`.
# MAGIC - The compute type and version, the Spark version and the Python version, each as its own value.
# MAGIC - One difference between an interactive notebook attached to compute and a job task (LESSON.md, section "Keep these workspace layers separate").
# MAGIC
# MAGIC Real paths stay in your workspace copy: redact every path before you export or share the notes.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Nothing to clean up: this assignment leaves no objects behind.
# MAGIC
# MAGIC Detach from your interactive compute if you no longer need it. Keep the notebook if you want to reuse its widget pattern in topic 09.
