# Databricks notebook source
# Worked solution for Assignment 01. UI paths and runtime values below are examples.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 01 — worked solution
# MAGIC
# MAGIC The assignment code with a note on each output, then an example deliverable with illustrative paths and versions.

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: `Spark version: <version>` and `Python version: <version>`, both from the attached compute.

# COMMAND ----------
# DBTITLE 1,Inspect the runtime
import sys

print(f"Spark version: {spark.version}")
print(f"Python version: {sys.version.split()[0]}")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: the names of the first ten entries of your user folder, or the fallback line when the attached compute cannot list it.

# COMMAND ----------
# DBTITLE 1,Explore Workspace files
from pathlib import Path

# The current identity from Spark SQL names the user folder to list under /Workspace/Users.
username = spark.sql("SELECT current_user()").first()[0]
try:
    print([item.name for item in sorted((Path("/Workspace/Users") / username).iterdir())[:10]])
except OSError:
    # The listing can fail for missing support or missing permission on the attached compute.
    print("Workspace files unavailable from Python. Open the Workspace UI instead.")

# COMMAND ----------
# DBTITLE 1,Create the name widget
# Creates the text widget `name`; a job task can pass its own value for the same name.
dbutils.widgets.text("name", "Learner")
# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: `Hello, Learner!` with the default value, or a greeting with the value you typed. An empty value raises `ValueError`.

# COMMAND ----------
# DBTITLE 1,Read the widget and print the greeting
name = dbutils.widgets.get("name").strip()
if not name:
    raise ValueError("Set the name widget to a non-empty value.")
print(f"Hello, {name}!")

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: `Notebook path: <path of this notebook>`, or a fallback line when the notebook context is unavailable on this compute.

# COMMAND ----------
# DBTITLE 1,Read the notebook path
try:
    context = dbutils.notebook.entry_point.getDbutils().notebook().getContext()
    print(f"Notebook path: {context.notebookPath().get()}")
except Exception:  # noqa: BLE001 - access to notebook context varies by compute
    print("Right-click the notebook in Workspace and choose **Copy > Path**.")
# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative only: take the values from your own run.
# MAGIC
# MAGIC - Workspace path: `/Workspace/Users/<workspace-user>/course/01-workspace/solution`
# MAGIC - Compute type/version: Serverless, environment 5 (illustrative); for classic compute, record its Databricks Runtime version.
# MAGIC - Spark: `<version printed by the runtime cell>`
# MAGIC - Python: `<version printed by the runtime cell>`
# MAGIC - Interactive versus job: an interactive notebook stays attached to its compute; a job task starts under the job's compute with its task parameters.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example answer to the written step
# MAGIC
# MAGIC Use `%run` for shared setup and `dbutils.notebook.run` for an isolated notebook execution with parameters, which returns an exit string.
