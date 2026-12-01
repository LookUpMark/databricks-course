# Databricks notebook source
# Assignment 14 - Databricks Apps (managed web apps in the workspace).
# Lists apps read-only through the authenticated Databricks SDK and documents
# an illustrative DAB resource snippet. This notebook deploys nothing.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 14 — Databricks Apps
# MAGIC
# MAGIC **Goal**: understand the serving layer of the stack and inspect live apps.
# MAGIC
# MAGIC Databricks Apps are managed app hosting in a workspace. Review the actual app details,
# MAGIC identity, permissions, and data access; do not assume access is inherited from Unity Catalog.
# MAGIC
# MAGIC ### App lifecycle and access are separate
# MAGIC
# MAGIC An app includes code, a launch manifest, approved workspace resources, managed compute,
# MAGIC and authorization. The launch manifest configures the app process. App configuration binds
# MAGIC workspace resources and grants access to the app service principal. This notebook does not deploy.
# MAGIC
# MAGIC The inventory shows both compute state and app state. An app can be stopped or crashed
# MAGIC even though its configuration remains. A running app consumes compute. In-memory values
# MAGIC and local temporary files do not survive a restart; persistent state needs a governed
# MAGIC store such as a table, Volume, or Lakebase database.
# MAGIC
# MAGIC CAN USE/CAN MANAGE govern who can use or manage the app. The app service principal and
# MAGIC signed-in user are separate authorization identities; either or both can be used by app
# MAGIC code. The app's share list does not by itself grant access to its underlying data.
# MAGIC
# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Explain the parts of a Databricks App and what their individual states mean.
# MAGIC - Distinguish sharing, the app service principal, and user authorization.
# MAGIC - Inspect existing apps and design a deployment for an appropriate product pattern.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Run the app inventory on supported notebook compute with SDK workspace authentication. If the SDK cannot authenticate or list apps, inspect them in the Databricks Apps UI. Use the existing inventory as evidence and keep the deployment part at the design stage.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Follow a request through a deployed app
# MAGIC
# MAGIC A browser request reaches the hosted application process. The process starts using the configured command in `app.yaml` and loads its application dependencies. It can call services configured for the app, such as a SQL warehouse or a model endpoint. A resource binding gives the app an environment-specific dependency. The app can reference its key with `valueFrom` in the `env` section of `app.yaml`. The app's configuration or bundle selects the actual resource in each environment. [App resources](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/resources)
# MAGIC
# MAGIC Opening the app requires app access. Data access is evaluated separately for the identity the code uses on a given call. For app authorization, the downstream call uses the app's service principal and its assigned grants. For user authorization, the app uses the signed-in user's delegated authority for the applicable request. Design a user-specific SQL display so it uses the intended user data scope. For a shared backend check, decide exactly what the shared app identity needs to read and avoid exposing its broader access through unrestricted requests.
# MAGIC
# MAGIC | Question | Where to investigate |
# MAGIC |---|---|
# MAGIC | Can I open the app? | App sharing and workspace access. |
# MAGIC | Is the service running? | App state, compute state and runtime logs where available. |
# MAGIC | Can it reach a configured warehouse or model? | Resource bindings and the identity used to call that dependency. |
# MAGIC | Can the caller see the intended rows? | Authorization mode and effective Unity Catalog grants. |
# MAGIC | What state survives a restart? | The external persistent store and its ownership or transaction contract. |

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Choose the simplest product for the request
# MAGIC
# MAGIC A recurring report of monthly paid revenue fits an AI/BI dashboard. It needs defined datasets, a warehouse and a published audience. An application that tracks a user's approval or preference needs an interactive workflow and durable operational state. A Lakebase database can store the workflow rows and provide transaction semantics. An agent interface needs a server and approved capability bindings, plus an evaluation set that checks tool use and grounded responses.
# MAGIC
# MAGIC Consider a project where users review a synthetic customer profile, save a follow-up status, and ask what the status means. The profile could come from a read-only synced table, while follow-up status belongs in a separate Postgres table owned by the app. A dashboard can summarize the aggregate. Add an agent only if the workflow needs flexible natural-language interaction and approved information sources. Identify how each kind of data should be read or changed and which product component owns it.
# MAGIC
# MAGIC Use the inventory to observe deployment and compute states at a point in time. An app can have a saved configuration and a stopped or failed process. An SDK list filtered by the caller is a sample of visible resources. If fields or entries are missing, compare the UI using the same workspace and an appropriately authorized identity before drawing conclusions.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Design a deployment and its acceptance checks
# MAGIC
# MAGIC For a future deployment, choose a development workspace and write down the application source revision, dependency file, launch command, resource bindings and chosen identity for each backend. Start with one health check that does not require user data. Then define an authorized request with a known result and a restricted request that should return only allowed data. If a transaction is part of the product, confirm it persists across a restart.
# MAGIC
# MAGIC Review the source, create or configure the approved app resource, and deploy a known revision. Separate configuration validation from runtime checks. During deployment the app starts from its launch command, so inspect its app state and logs if it cannot start. A healthy app process can still lack a resource grant or return an incorrect query, so inspect backend calls and user-visible results separately. Record the known-good revision and configuration for rollback. [Databricks Apps deployment](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/deploy)
# MAGIC
# MAGIC Use this plan to describe what you would verify in development. The current lab's evidence comes from existing app state, permissions and resource information visible to you. If an app is listed but its authorization details are unavailable, record the gap and describe what an authorized owner would inspect.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Run the SDK inventory cell and identify the visible `name`, `compute_state`, `app_state` and `url` values. Record any missing fields without assuming an app is absent.
# MAGIC 2. Use the workspace app switcher to open **Databricks Apps**, select one visible app and compare its **Overview** state and URL with the inventory.
# MAGIC 3. Inspect **Authorization** and **Share** where visible. Record whether you saw an app identity and which sharing permission categories appear. Keep actual IDs and users out of the deliverable.
# MAGIC 4. Inspect the example bundle resource in the notebook. Identify the source, launch configuration and resource bindings you would specify for your app design.
# MAGIC 5. Choose a dashboard, operational app, or agent interface for the proposed project. Record the identity it uses, the durable data dependency, and two expected outcomes for a development verification.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Lesson recap
# MAGIC
# MAGIC | Aspect | Detail |
# MAGIC |---|---|
# MAGIC | Configuration | A bundle may declare an `apps:` resource |
# MAGIC | Compute | Managed serverless app compute; inspect `compute_status.state` and `app_status.state` |
# MAGIC | Access | **Overview** shows app details; **Authorization** shows app identity; **Share** shows user/group access |
# MAGIC | Observation | Read app metadata and permissions; this notebook makes no changes |
# MAGIC
# COMMAND ----------
# MAGIC %md
# MAGIC ## The bundle resource (context — do NOT deploy in this exercise)
# MAGIC
# MAGIC ```yaml
# MAGIC resources:
# MAGIC   apps:
# MAGIC     example_app:
# MAGIC       name: example-app
# MAGIC       source_code_path: ../src/example_app
# MAGIC ```
# MAGIC
# MAGIC This YAML is illustrative only. It does not mean an app exists or is deployed.
# MAGIC
# COMMAND ----------
# DBTITLE 1,Exercise 1 — list apps via the REST API
from databricks.sdk import WorkspaceClient

client = WorkspaceClient()
apps = list(client.apps.list())
print(f"{len(apps)} app(s) visible to this identity")
for app in apps:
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
# MAGIC ## Check your work
# MAGIC
# MAGIC Observe the difference between compute state and app state. Explain which permission opens the app and which identity accesses its data. Record absent fields or an empty visible inventory with the context of your observation.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC In the app switcher, open **Databricks Apps**. Open each app's **Overview** page for
# MAGIC status/URL, **Authorization** for the app identity, and **Share** to inspect existing
# MAGIC `CAN USE`/`CAN MANAGE` permissions. Do not change sharing.
# MAGIC Then a markdown cell:
# MAGIC
# MAGIC 1. Redacted `<app-url>` reference(s) + permission categories (no user or group names).
# MAGIC 2. In one paragraph, choose a pattern for the project and explain why. Consider an
# MAGIC    analytics dashboard over curated Unity Catalog data, an operational app backed by
# MAGIC    Lakebase, or an agent interface powered by Agent Bricks.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep redacted notes from the inspection. This exercise creates no workspace resources to remove.
