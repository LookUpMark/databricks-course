# Assignment 14 — Databricks Apps

Worked example: [solution notebook](solution.py).

## Learning goals

- Explain the parts of a Databricks App and what their individual states mean.
- Distinguish sharing, the app service principal, and user authorization.
- Inspect existing apps and design a deployment for an appropriate product pattern.

## Before you start

Open the [assignment notebook](databricks_notebook_source.py) and run its read-only app inventory using the Databricks SDK's configured notebook authentication. If notebook authentication or the SDK call is unavailable, use the workspace UI fallback below and record the limitation. The exercise is observational; do not deploy, start, stop, or delete apps.

## 1. What an app consists of

A Databricks App is hosted application code plus its launch configuration, required workspace resources, runtime compute, and authorization. The launch manifest configures the app process. The app configuration binds workspace resources and grants the app identity the required access. The app runs on managed serverless compute, independently from the notebook compute used to inspect it.

| Concern | What to distinguish |
|---|---|
| App code and manifest | Source and launch command describe how the application starts. |
| App resources | Existing services such as SQL warehouses, model endpoints, jobs, volumes, or secrets that the app is allowed to use. Apps cannot create these resources on demand. |
| Compute state | Whether the app's managed compute is active or available. |
| App state | Whether the application is running, stopped, deploying, or crashed. A running app consumes compute; stopped apps preserve configuration without running compute. |
| App access | CAN USE/CAN MANAGE controls who can open or manage the app. |
| Data access | App authorization uses the app's service principal; user authorization uses the signed-in user's permissions. These can be used separately or together. |
| Persistent state | In-memory data and local temporary files do not survive an app restart. Use a governed persistent store such as Unity Catalog tables/Volumes or Lakebase when the product needs durable state. |

The service principal is the app's identity, not the identity of the person browsing its UI. Grant it only the resource permissions it needs. User authorization is useful when a request must respect each caller's Unity Catalog permissions; app authorization is useful for shared operations. App sharing permissions do not automatically grant data access.

The identity has concrete mechanics visible during inspection: each app gets its own service principal, separate from your user identity, whose credentials Databricks injects into the app's environment at runtime (`DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET`). The Databricks SDKs pick these up automatically, so app code authenticates as the app without personal access tokens — which is why downstream calls appear under the service principal rather than a developer identity. See [app authorization](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/auth).

This assignment only observes existing apps. It does not exercise deployment, resource configuration, or permission changes. For those workflows, use the approved development workspace and follow the [Databricks Apps lifecycle documentation](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/key-concepts).

Further viewing: a [Databricks Skill Builder deep dive](https://www.youtube.com/watch?v=CG5cYgPV4DQ) walks the Apps architecture, runtime, and authorization model — including how app actions run under the app's service principal and where logs and audit trails land. Parts of the session predate the product's general availability, so treat its roadmap remarks as historical.

## 2. Follow a request through a deployed app

A browser request reaches the hosted application process. The process starts using the configured command in `app.yaml` and loads its application dependencies. It can call services configured for the app, such as a SQL warehouse or a model endpoint. A resource binding gives the app an environment-specific dependency. The app can reference its key with `valueFrom` in the `env` section of `app.yaml`. The app's configuration or bundle selects the actual resource in each environment. [App resources](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/resources)

Opening the app requires app access. Data access is evaluated separately for the identity the code uses on a given call. For app authorization, the downstream call uses the app's service principal and its assigned grants. For user authorization, the app uses the signed-in user's delegated authority for the applicable request. Design a user-specific SQL display so it uses the intended user data scope. For a shared backend check, decide exactly what the shared app identity needs to read and avoid exposing its broader access through unrestricted requests.

| Question | Where to investigate |
|---|---|
| Can I open the app? | App sharing and workspace access. |
| Is the service running? | App state, compute state and runtime logs where available. |
| Can it reach a configured warehouse or model? | Resource bindings and the identity used to call that dependency. |
| Can the caller see the intended rows? | Authorization mode and effective Unity Catalog grants. |
| What state survives a restart? | The external persistent store and its ownership or transaction contract. |

## 3. Choose the simplest product for the request

A recurring report of monthly paid revenue fits an AI/BI dashboard. It needs defined datasets, a warehouse and a published audience. An application that tracks a user's approval or preference needs an interactive workflow and durable operational state. A Lakebase database can store the workflow rows and provide transaction semantics. An agent interface needs a server and approved capability bindings, plus an evaluation set that checks tool use and grounded responses.

Consider a project where users review a synthetic customer profile, save a follow-up status, and ask what the status means. The profile could come from a read-only synced table, while follow-up status belongs in a separate Postgres table owned by the app. A dashboard can summarize the aggregate. Add an agent only if the workflow needs flexible natural-language interaction and approved information sources. Identify how each kind of data should be read or changed and which product component owns it.

Use the inventory to observe deployment and compute states at a point in time. An app can have a saved configuration and a stopped or failed process. An SDK list filtered by the caller is a sample of visible resources. If fields or entries are missing, compare the UI using the same workspace and an appropriately authorized identity before drawing conclusions.

What the UI shows has a queryable counterpart: app audit events, including permission changes and the user-API scopes an app requests, land in the `system.access.audit` table for administrators to query, and an app's runtime output is available on its **Logs** page and at the `/logz` path of the app URL. If you lack the permissions to query these, record them as the places an authorized owner would look rather than treating the gap as an error. See [monitoring apps](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/monitor).

## 4. Design a deployment and its acceptance checks

For a future deployment, choose a development workspace and write down the application source revision, dependency file, launch command, resource bindings and chosen identity for each backend. Start with one health check that does not require user data. Then define an authorized request with a known result and a restricted request that should return only allowed data. If a transaction is part of the product, confirm it persists across a restart.

Review the source, create or configure the approved app resource, and deploy a known revision. Separate configuration validation from runtime checks. During deployment the app starts from its launch command, so inspect its app state and logs if it cannot start. A healthy app process can still lack a resource grant or return an incorrect query, so inspect backend calls and user-visible results separately. Record the known-good revision and configuration for rollback. [Databricks Apps deployment](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/deploy)

Use this plan to describe what you would verify in development. The current lab's evidence comes from existing app state, permissions and resource information visible to you. If an app is listed but its authorization details are unavailable, record the gap and describe what an authorized owner would inspect.

## 5. Guided walkthrough

1. Inspect the notebook output. For each visible app, review `name`, `compute_state`, `app_state`, and `url`; either state or URL may be absent. An empty list is a valid observation and may also reflect permissions, so do not treat it as proof that no app exists. Use placeholders for app names and URLs in saved notes.
2. In the workspace app switcher, open **Databricks Apps**. Compare the UI list with the notebook inventory. Open an app's **Overview** page and inspect its URL and displayed status, if present. Keep the actual URL in the workspace.
3. Inspect **Authorization** for the app identity/service principal. Use **Share** — the button on the app's **Overview** page, not part of the Authorization screen — only to inspect the existing access list and `CAN USE`/`CAN MANAGE` entries; do not add, remove, or change sharing. Record only permission categories, without user names, group names, or IDs.
4. The sample `apps:` YAML in the solution is illustrative only. It does not assert an app exists or is deployed. If working from the course repo, `databricks bundle summary --target dev` is read-only; do not deploy for this assignment.
5. Add a Markdown cell with redacted app names/URLs, states, and permission categories, or state that no app was visible. Explain which pattern best fits the project. Consider an analytics dashboard over Unity Catalog, an operational app backed by Lakebase, or an agent interface powered by Agent Bricks.

## Check your work

The SDK or UI inventory was inspected for app name, compute state, app state, and URL where available. Saved notes use redacted names/URLs and permission categories. Any empty result, missing field, or access limitation is clearly documented. No deployment or permission change is needed.

Observe the difference between compute state and app state. Explain which permission opens the app and which identity accesses its data. Record absent fields or an empty visible inventory with the context of your observation.

## Deliverable

Record `<app-url>` and the permission category (without naming users or groups), then explain which app pattern best fits this project and why.

## Cleanup

This is a read-only inspection exercise and creates no workspace resources to clean up.
