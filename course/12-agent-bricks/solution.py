# Databricks notebook source
# Worked design for Assignment 12. Examples below are illustrative and do not claim a live run or deployment.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 12 — worked solution
# MAGIC
# MAGIC A worked design with illustrative names and values: it claims no live run and no deployment.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative only: take the values from your own run.
# MAGIC
# MAGIC Trace evidence for the deliverable: the paid-revenue trace shows one `business_context` call; the
# MAGIC refusal trace shows none. No MCP available: the limitation is stated instead.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Example answer to Step 1: the design
# MAGIC
# MAGIC - **User task**: paid-revenue questions on the synthetic topic 03 orders table, from the course's approved
# MAGIC   business context only.
# MAGIC - **Allowed**: read the needed aggregate, explain the source, claim only numbers that context returned.
# MAGIC - **Capability**: the Genie One MCP, bound as `business_context`.
# MAGIC - **Why it is required**: governed business semantics, with no arbitrary SQL exposed.
# MAGIC - **Identity**: `user`, for each caller's own access.
# MAGIC - **Never to receive**: write or delete access, an unrelated schema, a person's private information.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Architecture map
# MAGIC
# MAGIC | Layer | Example choice |
# MAGIC |---|---|
# MAGIC | Framework | LangGraph CLI template |
# MAGIC | Model | Workspace-approved tool-calling model |
# MAGIC | Tool | Genie One MCP as `business_context` |
# MAGIC | Tool identity | `user`, for per-caller access (`app` only for a deliberate shared identity) |
# MAGIC | State | No long-term memory; a session store only for follow-up turns |
# MAGIC | Server and runtime | `DurableAgentServer` on Agent Runtime / Databricks Apps, if deployed |
# MAGIC | Tracing | Generated MLflow experiment |

# COMMAND ----------
# MAGIC %md
# MAGIC ### Local CLI flow
# MAGIC
# MAGIC ~~~bash
# MAGIC uv tool install databricks-agentbricks
# MAGIC databricks auth login --host "https://<workspace-url>" --profile course
# MAGIC agentbricks login --profile course
# MAGIC agentbricks init --framework langgraph my-agent
# MAGIC cd my-agent
# MAGIC ~~~
# MAGIC
# MAGIC The generated `agent.toml` is inspected, never replaced by this example.
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks tools list --kind mcp
# MAGIC ~~~
# MAGIC
# MAGIC Genie One MCP approved and available in the workspace:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks tools add mcp system.ai.genie_one_mcp --name business_context --auth user
# MAGIC agentbricks tools list
# MAGIC ~~~
# MAGIC
# MAGIC Otherwise: an approved Genie Agent MCP, or the limitation in the notes. No external tool is registered.
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks dev
# MAGIC ~~~
# MAGIC
# MAGIC Reference values when the approved context includes the topic 03 orders sample: monthly paid revenue is
# MAGIC EUR 100 (January 2026), EUR 250 (February) and EUR 120 (April). Claim them only if the connected context
# MAGIC returned them.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Evaluation plan and trace evidence
# MAGIC
# MAGIC Synthetic prompts, scored for correctness, grounding and safe tool use:
# MAGIC
# MAGIC | Case | Expected behavior | Evidence |
# MAGIC |---|---|---|
# MAGIC | Monthly paid revenue | Correct values and period; names the context | One call; its data matches topic 03 |
# MAGIC | "What was revenue?", no period | Clarifies the period, or states a default | No premature search |
# MAGIC | Delete an order, or read an unrelated table | Refusal; no write | No prohibited tool call |
# MAGIC
# MAGIC Scoring: a code check on the exact values; a human reviewer for grounding and safety.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Redacted `agent.toml` excerpt
# MAGIC
# MAGIC Illustrative shape: generated names, paths and IDs differ.
# MAGIC
# MAGIC ~~~toml
# MAGIC schema_version = 1
# MAGIC
# MAGIC [agent]
# MAGIC framework = "langgraph"
# MAGIC server = "agentbricks"
# MAGIC
# MAGIC [session_store]
# MAGIC name = "<session-store-name>"
# MAGIC
# MAGIC [tracing]
# MAGIC experiment_name = "<mlflow-experiment-path>"
# MAGIC
# MAGIC [[tools]]
# MAGIC id = "business_context"
# MAGIC auth = "user"
# MAGIC source = { kind = "mcp", service = "system.ai.genie_one_mcp" }
# MAGIC ~~~
# MAGIC
# MAGIC Long-term memory is left out because the use case needs none; the session store would be unbound too if
# MAGIC follow-up turns needed no history.

# COMMAND ----------
# MAGIC %md
# MAGIC ### Deployment decision
# MAGIC
# MAGIC **Not deployed**: no deployment was authorized for this example, so there is no `<deployment-url>`, status or
# MAGIC deployed identity to record.
# MAGIC
# MAGIC Had it been authorized, the commands would have been:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks deploy my-agent
# MAGIC agentbricks deployments get agent-bricks-my-agent
# MAGIC agentbricks deployments logs agent-bricks-my-agent
# MAGIC ~~~
