# Course index

Start at 01 and follow the guide in each topic. Read `LESSON.md` before opening the exercise notebook. Complete its deliverable, then review `solution.py`. Workspace links, resource IDs, and permission notes inside solutions are examples. Keep real workspace outputs in the workspace; use placeholders for workspace-specific values in notes saved or shared outside it.

| # | Topic | Main requirement or dependency |
|---|---|---|
| 01 | [Workspace and notebooks](01-workspace/README.md) | Workspace user folder and notebook compute |
| 02 | [Unity Catalog](02-unity-catalog/README.md) | Writable catalog or dedicated existing schema, and a workspace with Unity Catalog volumes |
| 03 | [Create a Genie Agent](03-genie/README.md) | Topic 02 schema and permission to use a pro or serverless SQL warehouse |
| 04 | [Call a Genie Agent from Python](04-genie-agents/README.md) | Topic 03 Genie Agent, notebook authentication, and access to its Chat mode API |
| 05 | [Agents with MLflow](05-agents/README.md) | Topic 03 orders table, a chat-serving endpoint, and MLflow |
| 06 | [MLflow experiments](06-mlflow-experiments/README.md) | Notebook compute with MLflow |
| 07 | [AI/BI dashboards](07-dashboards/README.md) | Topic 03 orders table, SQL warehouse, and dashboard permissions |
| 08 | [Medallion ETL](08-etl-pipelines/README.md) | Topic 02 schema and notebook compute with Delta support |
| 09 | [Lakeflow Jobs](09-lakeflow-jobs/README.md) | [Bundle setup](../README.md#run-the-bundle), Topic 02 schema, serverless Jobs and Pipelines, sample taxi data |
| 10 | [Databricks CLI](10-cli-mastery/README.md) | Topic 02 volume and the topic 09 job, local terminal with `jq` |
| 11 | [Lakebase](11-lakebase/README.md) | Inspect Lakebase projects and synced tables. Free Edition learners reuse or create the account's one project; shared workspaces require an assigned project. Sync is optional. |
| 12 | [Agent Bricks](12-agent-bricks/README.md) | Agent Bricks CLI and compatible workspace/model access |
| 13 | [Genie Ontology](13-genie-ontology/README.md) | Topic 03 `orders` table and access to relevant Unity Catalog/Genie features |
| 14 | [Databricks Apps](14-databricks-apps/README.md) | Apps feature access. If no app is visible, record that result. |

Use the same personal catalog/schema for the linked labs. Features can vary by workspace. Follow each lesson's fallback when a feature is unavailable and record that limit in the deliverable. See the [root README](../README.md) for setup, cleanup, and the bundle layout.
