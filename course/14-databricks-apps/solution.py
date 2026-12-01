# Databricks notebook source
# Worked solution for Assignment 14. This is an observer exercise only.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 14 — worked solution
# MAGIC
# MAGIC The read-only app inventory with its expected output, the sample bundle resource and an example report.

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: a first line `<n> app(s) visible to this identity`, then one dictionary per visible app with `name`, `compute_state`, `app_state` and `url`; a missing state or URL shows as `None`.
# MAGIC With an empty list, the count line is the only output.

# COMMAND ----------
# DBTITLE 1,Read-only workspace app inventory
from databricks.sdk import WorkspaceClient

# Authenticates through the SDK's configured notebook authentication.
client = WorkspaceClient()
# Lists only the apps visible to this identity; the call is read-only.
apps = list(client.apps.list())
print(f"{len(apps)} app(s) visible to this identity")
for app in apps:
    # The two states sit in nested status objects; getattr yields None for a missing field instead of raising.
    compute_status = getattr(app, "compute_status", None)
    app_status = getattr(app, "app_status", None)
    print(
        {
            "name": getattr(app, "name", None),
            "compute_state": getattr(compute_status, "state", None),
            "app_state": getattr(app_status, "state", None),
            "url": getattr(app, "url", None),
        }
    )

# COMMAND ----------
# MAGIC %md
# MAGIC ## Sample app resource configuration (illustrative only)
# MAGIC
# MAGIC ```yaml
# MAGIC resources:
# MAGIC   apps:
# MAGIC     example_app:
# MAGIC       name: example-app
# MAGIC       source_code_path: ../src/example_app
# MAGIC ```
# MAGIC
# MAGIC This snippet is a configuration example, not a deployed app or evidence that the source directory exists.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Example report, not workspace evidence: record only what your own run showed.
# MAGIC
# MAGIC ```text
# MAGIC Apps visible: one app, recorded as `<app-name>` with `<app-url>`; compute_state and app_state as observed.
# MAGIC Authorization: permission categories only, for example `CAN USE`; the app's service principal noted.
# MAGIC Fit: an operational app backed by Lakebase (the paragraph below gives the reasons).
# MAGIC ```
# MAGIC
# MAGIC Illustrative answer to the paragraph on the app pattern: an operational app backed by Lakebase, because saving a follow-up status needs durable operational state; the app reads the profile from a read-only synced table and its identity gets only the grants for those two operations.
