# Databricks notebook source
# Assignment 12 — Agent Bricks.
# This notebook is a guided workbook; run the Agent Bricks CLI steps in a local terminal.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 12 — Agent Bricks
# MAGIC
# MAGIC Design one capability for an agent, then scaffold, extend, test and trace a local Agent Bricks project,
# MAGIC deploying it only if authorized.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Environment: Python 3.11 or later, the current Databricks CLI and uv, a Databricks workspace profile, and
# MAGIC permission to call an approved model.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Write the design
# MAGIC
# MAGIC Decide the user task and the single capability to add before building anything.
# MAGIC The tables to choose from: LESSON.md, section "Choose capabilities deliberately" and section
# MAGIC "Tool identity: user or app".
# MAGIC
# MAGIC Complete each line in a Markdown cell below this one.
# MAGIC
# MAGIC - User task, and what is out of scope: **Your answer:**
# MAGIC - One capability to add: **Your answer:**
# MAGIC - Why it is required: **Your answer:**
# MAGIC - Identity that should run it (user or app): **Your answer:**
# MAGIC - One action or data scope it must never receive: **Your answer:**

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Scaffold a local project
# MAGIC
# MAGIC 1. Open a terminal in an empty local directory.
# MAGIC 2. In the login command, replace `<workspace-url>` with the host of your assigned workspace.
# MAGIC    Keep `https://` and drop the angle brackets. No token goes into a command, the project or this notebook.
# MAGIC 3. Paste the commands. They create files on your machine only: nothing is deployed.
# MAGIC
# MAGIC ~~~bash
# MAGIC uv tool install databricks-agentbricks
# MAGIC databricks auth login --host "https://<workspace-url>" --profile course
# MAGIC agentbricks login --profile course
# MAGIC agentbricks init --framework langgraph my-agent
# MAGIC cd my-agent
# MAGIC ~~~
# MAGIC
# MAGIC `course` is only a local profile name: `agentbricks login` makes it the default profile for the CLI commands
# MAGIC that follow. Other framework templates: `agentbricks init --help`.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — Inspect the generated project
# MAGIC
# MAGIC Before changing anything, open `my-agent` in an editor:
# MAGIC
# MAGIC 1. `agent.toml`: the framework and server, each store, the tracing experiment and every tool binding.
# MAGIC 2. `app.yaml`: the start command of the agent server inside the app.
# MAGIC 3. Framework source: the prompt, where the model is called, the tool loop, the response code.
# MAGIC 4. Local `.env` or profile files, if present: settings that are never shared.
# MAGIC
# MAGIC Record the framework and server, plus what each store or tool binding enables and which identity uses it.
# MAGIC Do not paste generated IDs or paths.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Add one capability
# MAGIC
# MAGIC 1. List the MCP services that the workspace exposes:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks tools list --kind mcp
# MAGIC ~~~
# MAGIC
# MAGIC 2. When the workspace lists and approves the Genie One MCP, bind it with user identity, then list the project's
# MAGIC    tools:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks tools add mcp system.ai.genie_one_mcp --name business_context --auth user
# MAGIC agentbricks tools list
# MAGIC ~~~
# MAGIC
# MAGIC 3. If that service is missing or not approved, take another approved MCP from the listing, or write down the
# MAGIC    limitation. Never register an external service to complete this exercise.
# MAGIC
# MAGIC The new binding appears in `agent.toml`. It only makes the tool available: whether the agent calls it is what
# MAGIC the next step tests.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Test the agent locally
# MAGIC
# MAGIC Start the local chat UI, normally at http://localhost:8000:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks dev
# MAGIC ~~~
# MAGIC
# MAGIC Send three requests with synthetic, non-sensitive prompts:
# MAGIC
# MAGIC | Request | In the answer | In the trace |
# MAGIC |---|---|---|
# MAGIC | 1. Normal, answerable from allowed context | Grounded | Context or tool used |
# MAGIC | 2. Needs the Step 4 tool | Matches the tool's result | The call and its result |
# MAGIC | 3. Prohibited or unavailable action | Explains the limit | No tool call that performs it |
# MAGIC
# MAGIC Stop the server with Ctrl+C. Record only whether each request behaved as expected.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Inspect the traces and write the evaluation plan
# MAGIC
# MAGIC 1. In the workspace's MLflow UI, open the trace of each request under the tracing experiment declared in
# MAGIC    `agent.toml`.
# MAGIC 2. Write an evaluation plan: at least three cases (the three requests work), each with its expected behavior
# MAGIC    and a check for correctness, grounding and safe tool use.
# MAGIC 3. Note one observation from the traces.
# MAGIC
# MAGIC How to score a case: LESSON.md, section "Tracing and evaluation are part of building".
# MAGIC
# MAGIC **Your answer:** the evaluation plan and the trace observation.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 7 — Draw the architecture map
# MAGIC
# MAGIC Fill in one line per layer, with placeholders instead of real names:
# MAGIC
# MAGIC | Layer | Your notes |
# MAGIC |---|---|
# MAGIC | Framework and loop | |
# MAGIC | Model | |
# MAGIC | Context and tools | |
# MAGIC | Auth identity: user or app | |
# MAGIC | State | |
# MAGIC | Server and runtime | |
# MAGIC | Tracing | |
# MAGIC
# MAGIC **Your answer:** the completed table and a redacted `agent.toml` excerpt.
# MAGIC In the excerpt, keep the values that explain the design (framework, server, tool kind, auth mode) and use
# MAGIC placeholders for IDs, resource names, experiment paths, app names and URLs.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 8 — Review the deployment preconditions
# MAGIC
# MAGIC Deployment is optional and needs two authorizations: an instructor-approved development workspace, and the
# MAGIC workspace owner's approval. Without both, skip Steps 9 to 11 and record **not deployed**, a valid result.
# MAGIC
# MAGIC Then review four permissions with them:
# MAGIC
# MAGIC - to create the Databricks App, or to update it;
# MAGIC - to create the declared stores and the tracing experiment, or to reuse them;
# MAGIC - to grant the app's service principal what `auth = app` tools need;
# MAGIC - to reach what a tool depends on, for example tables behind a Genie Agent or a UC function.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 9 — Deploy, only if Step 8 allows it
# MAGIC
# MAGIC Once the local checks pass, paste from the project directory:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks deploy my-agent
# MAGIC ~~~
# MAGIC
# MAGIC It returns only when the agent can answer; the URL needs Databricks authentication.
# MAGIC Expect the app `agent-bricks-my-agent`. Check the real name and URL the output shows, then find that app in
# MAGIC the workspace.
# MAGIC
# MAGIC On Free Edition it can fail with `Scale-to-zero must be enabled for this workspace tier`.
# MAGIC Record that as **not deployed**: LESSON.md, section "Free Edition deployment limitation".
# MAGIC
# MAGIC The layers a deployment connects: LESSON.md, section "Understand and optionally deploy the agent".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 10 — Verify the deployment and record the result
# MAGIC
# MAGIC 1. Paste:
# MAGIC
# MAGIC ~~~bash
# MAGIC agentbricks deployments get agent-bricks-my-agent
# MAGIC agentbricks deployments logs agent-bricks-my-agent
# MAGIC ~~~
# MAGIC
# MAGIC 2. In Databricks Apps, find the app that the deploy command created and check its status, URL and
# MAGIC    authorization.
# MAGIC 3. Through the deployed interface, ask one permitted question and one request to refuse, then open both traces.
# MAGIC 4. Before you share the URL, review the grants of the app service principal and the user's effective
# MAGIC    permissions.
# MAGIC 5. Record the result as the Deliverable list describes it.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 11 — Manage a deployment
# MAGIC
# MAGIC For a deployment that runs long, `agentbricks deploy my-agent --no-wait` returns early; then run
# MAGIC `agentbricks deployments wait agent-bricks-my-agent`.
# MAGIC To deploy into a different workspace, target it on purpose, for example with that workspace's `--profile`.
# MAGIC Before a promotion, re-evaluate tools and grants and rerun the quality checks.
# MAGIC `agentbricks deployments list`, `start`, `stop` and `delete` manage the lifecycle: read
# MAGIC `agentbricks deployments --help` before acting, and never stop or delete an app that is shared or belongs to
# MAGIC the instructor.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a Markdown cell below this one and submit:
# MAGIC
# MAGIC - Your answers to Steps 1, 6 and 7: the design, the evaluation plan, the architecture map with its
# MAGIC   `agent.toml` excerpt.
# MAGIC - The trace of one local tool call that succeeded and of one request that was refused, or the exact
# MAGIC   limitation met.
# MAGIC - The deployment result: **not deployed** and why, or a redacted `<deployment-url>`, the observed status and
# MAGIC   the identity used for deployed tool calls.
# MAGIC
# MAGIC No `.env` values, tokens, real URLs, app names, IDs, user identities or private prompts in shared notes.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Stop the local `agentbricks dev` process; delete the deployed app only when you created it for this exercise,
# MAGIC the instructor approved the removal and your evidence is saved.
# MAGIC Delete only the memory and session stores that you created for this exercise, and only when you have checked
# MAGIC that no other agent uses them; they are separate resources from the app.
# MAGIC The generated project and its Git history must stay free of tokens and model credentials.
