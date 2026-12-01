# Databricks notebook source
# Assignment 14 - Databricks Apps (managed web apps in the workspace).
# Lists apps read-only through the authenticated Databricks SDK and inspects them
# in the Databricks Apps UI. This notebook deploys nothing.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 14 — Databricks Apps
# MAGIC
# MAGIC List the apps visible to your identity with the Databricks SDK, check one of them in the UI and write the short report listed under Deliverable.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Environment: the inventory cell uses the SDK's configured notebook authentication; if that is unavailable, record the limitation and use the UI in Step 2.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — List the apps visible to your identity
# MAGIC
# MAGIC Run **Exercise 1 — list apps via the REST API**: it prints how many apps are visible and one line per app, and it changes nothing.
# MAGIC
# MAGIC Each printed line holds four values. Write down `name`, `compute_state`, `app_state` and `url`. A missing state or URL is recorded as absent.
# MAGIC An empty list is a valid observation, not proof that no app exists.
# MAGIC If the cell cannot authenticate or list apps, record the limitation and take the inventory from the UI in Step 2.

# COMMAND ----------
# DBTITLE 1,Exercise 1 — list apps via the REST API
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
# MAGIC ## Step 2 — Compare the inventory with the Databricks Apps UI
# MAGIC
# MAGIC Look only from here on: do not start, stop, deploy or delete any app.
# MAGIC
# MAGIC 1. Open the workspace app switcher. Choose **Databricks Apps**.
# MAGIC 2. Check that the UI list matches the notebook inventory; note any app that appears in only one of them.
# MAGIC 3. Open the **Overview** page of one app: write down the URL and the status it displays, if any.
# MAGIC
# MAGIC Real app names and URLs stay in the workspace: in saved notes use a placeholder name and `<app-url>`.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — Inspect the app identity and the access list
# MAGIC
# MAGIC Stay on the same app and keep reading only.
# MAGIC
# MAGIC 1. Open **Authorization** and note whether the app's service principal (its identity) is shown.
# MAGIC 2. Open **Share**: note which of `CAN USE` and `CAN MANAGE` the current access list holds.
# MAGIC 3. Do not add, remove or change any sharing entry.
# MAGIC 4. Authorization details not shown? Write down that gap and what an owner with access would check.
# MAGIC
# MAGIC Write down permission categories only. Leave out user names, group names and IDs.
# MAGIC
# MAGIC App access versus data access: LESSON.md, section "What an app consists of".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Read the bundle summary (optional)
# MAGIC
# MAGIC Only if you are working from the course repo, you may run this read-only command; it changes nothing:
# MAGIC
# MAGIC ```bash
# MAGIC databricks bundle summary --target dev
# MAGIC ```
# MAGIC
# MAGIC Do not deploy for this assignment. The `apps:` sample in the solution is illustrative and does not show that an app exists.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Write the report
# MAGIC
# MAGIC Add a Markdown cell below this one with:
# MAGIC
# MAGIC - The inventory, redacted: per app, a placeholder name, `<app-url>` and both states; for the app inspected
# MAGIC   in Steps 2 and 3, its permission categories; or one line saying that no app was visible.
# MAGIC - One paragraph on the pattern that fits the project best, and why. Candidates:
# MAGIC   - analytics dashboard over Unity Catalog
# MAGIC   - operational app backed by Lakebase
# MAGIC   - agent interface powered by Agent Bricks
# MAGIC
# MAGIC How to choose: LESSON.md, section "Choose the simplest product for the request".
# MAGIC
# MAGIC **Your answer:**

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC - The redacted inventory: per visible app, `<app-url>`, `compute_state` and `app_state`; for the app
# MAGIC   inspected in Steps 2 and 3, the permission categories seen; or the note that no app was visible.
# MAGIC - One paragraph choosing the app pattern for the project and saying why.
# MAGIC
# MAGIC No user or group names, no IDs, no real URLs.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Nothing to remove: the inspection creates no resources. Keep your redacted notes.
