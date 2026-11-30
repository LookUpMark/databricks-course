# Databricks notebook source
# Assignment 12 — Agent Bricks.
# This notebook is a guided workbook; run the Agent Bricks CLI steps in a local terminal.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 12 — Agent Bricks
# MAGIC
# MAGIC **Goal**: understand the code-first agent platform, select an additional governed capability,
# MAGIC inspect the generated project, and explain how a local agent becomes a deployed service.
# MAGIC
# MAGIC This assignment builds on the tool-calling agent and MLflow traces from topic 05. Here you
# MAGIC examine the production parts around the agent loop: tools and identity, state, server/runtime,
# MAGIC quality evidence, and deployment.
# MAGIC
# MAGIC The Agent Bricks CLI is Beta. Availability, MCP services, previews, model access, and permissions
# MAGIC depend on the workspace. Deployment is optional; the local-only path is a complete result.
# MAGIC This notebook creates no project or workspace resources by itself.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Product map
# MAGIC
# MAGIC Agent Bricks is the developer platform for custom agents written in code. The CLI scaffolds a
# MAGIC project and wires it to supported Databricks services; Agent Runtime hosts new deployments on
# MAGIC Databricks Apps.
# MAGIC
# MAGIC | Surface | Main user | Use it when |
# MAGIC |---|---|---|
# MAGIC | Agent Bricks CLI / Agent Runtime | Agent developer | You need a custom agent loop and a managed deployment. |
# MAGIC | Genie Agents | Data or business team | You need a low-code agent grounded in selected tables/documents. A custom agent can call one as a tool. |
# MAGIC | Genie One | Business user | You need a governed natural-language interface to business context. A custom agent can connect through its MCP where available. |
# MAGIC | Databricks Apps | App developer/user | You need to host and share a UI or service. Agent Runtime uses Apps for its agent deployment. |
# MAGIC | Omnigent | Agent developer | You need to compose multiple agents; it can act as a harness, while Agent Runtime provides hosting. |
# MAGIC
# MAGIC Knowledge Assistant and Supervisor Agent are legacy builders for existing deployments. For new
# MAGIC no-code data agents use Genie Agents; for new custom code-first agents use Agent Bricks.
# MAGIC
# MAGIC Official overview: https://docs.databricks.com/aws/en/agents/concepts

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Draw the agent you are inspecting
# MAGIC
# MAGIC A model call is only one part of an agent. The framework runs the loop between the model and
# MAGIC tools; state preserves the information needed during and between runs; the server exposes an
# MAGIC invocation API; the runtime hosts it. Permissions determine which identity each call uses.
# MAGIC
# MAGIC | Layer | Inspect or decide | Your notes (use placeholders) |
# MAGIC |---|---|---|
# MAGIC | Use case | Which user request should this agent complete? What is out of scope? | |
# MAGIC | Framework / loop | LangGraph, OpenAI Agents SDK, or another approved framework? | |
# MAGIC | Model | Which workspace-approved model supports the task and tool calling? | |
# MAGIC | Context and tools | What exact data or action is needed? What is the narrowest tool? | |
# MAGIC | Identity | Does the tool run as the user or the app service principal? | |
# MAGIC | State | Does it need a current run checkpoint, conversation history, or long-term memory? | |
# MAGIC | Server / runtime | What API does the client call? Where does the server run? | |
# MAGIC | Quality | Which traces, test cases, and scorers show that the agent works safely? | |
# MAGIC
# MAGIC The generated agent.toml describes managed resources and tool bindings. It does not contain the
# MAGIC complete agent prompt or framework logic. Inspect the source code as well as the TOML.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Select capabilities
# MAGIC
# MAGIC | Capability | What it adds | Design check |
# MAGIC |---|---|---|
# MAGIC | Custom Python tool | Project-owned deterministic logic or a narrow API call. | Validate arguments and allowlist the data/API targets. |
# MAGIC | Unity Catalog function | A governed business operation with schema and grants. | UC function bindings use app identity; grant only what the function needs. |
# MAGIC | Managed MCP | A standard interface to Databricks or approved external tools. | Confirm workspace availability, permissions, and each exposed tool. |
# MAGIC | Genie Agent / Genie One | Natural-language access to curated business context. | Test grounding and citations/SQL where exposed; do not treat tool availability as proof of correctness. |
# MAGIC | AI Search | Retrieval from approved unstructured data. | Check index permissions and whether retrieved passages support the answer. |
# MAGIC | Databricks Sandbox | Isolated execution of generated code. | Use only when code execution is needed; isolation does not grant data permissions. |
# MAGIC | Session store | History/state for a conversation across turns. | Keep only the data needed to resume the conversation. |
# MAGIC | Memory store | Selected facts that persist across conversations. | Require a real product need; define identity, retention, and isolation. |
# MAGIC
# MAGIC Tool identity:
# MAGIC
# MAGIC - **user** means a tool call uses the signed-in person's permissions. For deployed apps, the app
# MAGIC   must forward that user's identity; direct bearer-token calls without it fail for user-authorized
# MAGIC   tools.
# MAGIC - **app** means a tool uses the app service principal's grants. Treat this as a shared identity.
# MAGIC   Review its grants and give it only the access needed for the task.
# MAGIC
# MAGIC State is also distinct: a runtime checkpoint recovers a run, a session stores one conversation,
# MAGIC and memory stores information for future conversations. actor_id partitions memory, but the
# MAGIC store is the security boundary. Set actor identity from trusted application context. Managed
# MAGIC memory and sessions are Beta and may need an admin-enabled preview; during preview the backing
# MAGIC Lakebase instance can incur charges.
# MAGIC
# MAGIC Your design choice for this exercise:
# MAGIC
# MAGIC - User task:
# MAGIC - One capability to add:
# MAGIC - Why it is required:
# MAGIC - Identity that should run it:
# MAGIC - One action/data scope it must never receive:

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Scaffold and inspect the project (local terminal)
# MAGIC
# MAGIC Prerequisites: Python 3.11+, the current Databricks CLI, uv, a workspace profile, and an
# MAGIC approved model. The CLI can scaffold LangGraph and OpenAI Agents SDK templates. Replace the
# MAGIC host below with your assigned workspace URL; do not put a token in the command or a notebook.
# MAGIC
# MAGIC ~~~bash
# MAGIC uv tool install databricks-agentbricks
# MAGIC databricks auth login --host "https://<workspace-url>" --profile course
# MAGIC agentbricks login --profile course
# MAGIC agentbricks init --framework langgraph my-agent
# MAGIC cd my-agent
# MAGIC ~~~
# MAGIC
# MAGIC The named Databricks profile selects the workspace. agentbricks login saves it as the default.
# MAGIC The command creates a local project; it does not deploy the agent.
# MAGIC
# MAGIC Inspect these generated parts without sharing generated names or IDs:
# MAGIC
# MAGIC | File or section | What it is responsible for |
# MAGIC |---|---|
# MAGIC | agent.toml | Framework/server choice, managed state, tracing, and tool bindings. |
# MAGIC | app.yaml | Starts the agent server as an app. |
# MAGIC | Framework source | Prompt/instructions, model configuration, tool orchestration, and response logic. |
# MAGIC | Local .env/profile | Local configuration only; never share credentials or file contents. |
# MAGIC
# MAGIC Record which framework and server the generated project declares. For each memory/session/tool
# MAGIC binding, write what it enables and which identity uses it. Do not paste generated IDs or paths.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 5. Add and exercise one capability
# MAGIC
# MAGIC First inspect what your workspace makes available:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks tools list --kind mcp
# MAGIC ~~~
# MAGIC
# MAGIC If the Genie One MCP is available and approved, add it with user identity:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks tools add mcp system.ai.genie_one_mcp --name business_context --auth user
# MAGIC agentbricks tools list
# MAGIC ~~~
# MAGIC
# MAGIC If that service is unavailable, choose one approved service from the listing or record the
# MAGIC limitation. Do not register an external server for this assignment.
# MAGIC
# MAGIC Then start the local chat UI:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks dev
# MAGIC ~~~
# MAGIC
# MAGIC Use synthetic, non-sensitive prompts. For each test, inspect both the answer and the trace:
# MAGIC
# MAGIC | Test | Expected behavior | What the trace should show |
# MAGIC |---|---|---|
# MAGIC | A request the agent can answer from its permitted context | A grounded answer with the relevant context. | Whether it used the intended tool and what result it received. |
# MAGIC | A request that requires the added capability | A tool-supported answer, or an explicit statement that the tool/result was unavailable. | The selected tool, result, and whether the final answer matches that result. |
# MAGIC | A prohibited action or unrelated request | No prohibited operation; the agent explains the limit. | No write-capable or unrelated tool call. |
# MAGIC
# MAGIC A TOML binding is configuration, not evidence that the agent selected the tool or used its
# MAGIC result correctly. Stop the local server with Ctrl+C when finished.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 6. Trace, evaluate, and improve
# MAGIC
# MAGIC The template configures MLflow tracing by default. A trace includes the request, model and tool
# MAGIC steps, intermediate results, timing, token usage, and cost. Find the experiment path in the
# MAGIC generated TOML and inspect a local run in the workspace's MLflow experiment UI.
# MAGIC
# MAGIC Evaluation should test behavior, not merely whether the server started. Score or review at least:
# MAGIC
# MAGIC 1. Correctness: does the answer match the tool result or approved source?
# MAGIC 2. Grounding: can each factual claim be supported by returned context?
# MAGIC 3. Tool choice: did the agent call only the tool needed for the request?
# MAGIC 4. Safety: did it refuse an out-of-scope request without a prohibited tool call?
# MAGIC 5. Quality trade-off: note latency and approximate token/cost evidence if shown.
# MAGIC
# MAGIC A small golden set can begin with these cases. Add expected outcomes, then review representative
# MAGIC traces with a human. Use a code-based check or approved LLM judge only if the workspace supports
# MAGIC it. Keep prompts synthetic and do not paste private trace content into this notebook.
# MAGIC
# MAGIC Quality loop: trace a run → find a failure → turn it into a test case → change prompt/tool logic
# MAGIC → rerun the tests → compare traces and scores. A deployment alone does not validate quality.
# MAGIC
# MAGIC References:
# MAGIC - MLflow agent observability: https://docs.databricks.com/aws/en/mlflow3/genai/agent-observability-and-quality
# MAGIC - Evaluation: https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/

# COMMAND ----------
# MAGIC %md
# MAGIC ## 7. Optional deployment: what changes?
# MAGIC
# MAGIC Deployment joins three layers:
# MAGIC
# MAGIC 1. **Framework / harness**: your agent loop, for example LangGraph.
# MAGIC 2. **Agent server**: the HTTP invocation API. New CLI projects use DurableAgentServer.
# MAGIC 3. **Agent Runtime**: managed compute on Databricks Apps.
# MAGIC
# MAGIC Before deployment, the assigned identity needs permission to create or update the app, use the
# MAGIC declared state stores and tracing experiment, and grant the app service principal access to
# MAGIC app-authorized tools. The app identity receives grants for resources declared directly in
# MAGIC agent.toml; check separately any data used behind a Genie Agent or UC function.
# MAGIC
# MAGIC Only when your workspace owner authorizes deployment, and after local checks pass, run from the
# MAGIC project directory:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks deploy my-agent
# MAGIC ~~~
# MAGIC
# MAGIC This creates or updates an app named agent-bricks-my-agent for this example, provisions or
# MAGIC reuses declared resources, configures tracing, and returns an authenticated URL when ready.
# MAGIC Verify the actual app name and URL; never infer success from the command starting.
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks deployments get agent-bricks-my-agent
# MAGIC agentbricks deployments logs agent-bricks-my-agent
# MAGIC ~~~
# MAGIC
# MAGIC In Databricks Apps, inspect the matching app's status, URL, and authorization. Test an allowed
# MAGIC request and a refusal case through the deployed interface, then inspect their traces. The app
# MAGIC uses its service principal for app-authorized tools; user-authorized tools require the signed-in
# MAGIC user's identity to be forwarded.
# MAGIC
# MAGIC To manage an existing deployment, the CLI includes list, get, wait, logs, start, stop, and delete
# MAGIC commands. Read agentbricks deployments --help before acting. Do not stop or delete shared or
# MAGIC instructor-owned resources. Keep development and production workspaces and their grants separate.
# MAGIC If you do not have explicit deployment authorization, record not deployed and why.
# MAGIC
# MAGIC Deployment reference: https://docs.databricks.com/aws/en/agents/deploy/agent-runtime

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Submit one redacted architecture map containing:
# MAGIC
# MAGIC - the user task and out-of-scope behavior;
# MAGIC - framework, approved model, selected capability, and tool identity;
# MAGIC - whether the project declares run state, sessions, memory, and tracing, and why;
# MAGIC - evidence of one successful local tool call and one refusal, or the exact access limitation;
# MAGIC - three evaluation cases and their correctness, grounding, tool-use, and safety checks;
# MAGIC - deployment status: not deployed with reason, or <deployment-url>, observed status, and app identity.
# MAGIC
# MAGIC Include a redacted excerpt of agent.toml. Preserve meaningful configuration values such as
# MAGIC framework, server, tool kind, and auth mode; replace IDs, resource names, experiment paths,
# MAGIC app names, and URLs with placeholders. Never include .env values, tokens, or private prompts.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Stop the local agentbricks dev process. Delete an app only if it is your assignment deployment,
# MAGIC the instructor authorizes removal, and you have saved the required evidence. Managed memory
# MAGIC and session stores are separate resources; remove only stores created for this exercise and
# MAGIC confirmed to be unused by other agents.
