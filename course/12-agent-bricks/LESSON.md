# Assignment 12 — Agent Bricks

Worked example: [solution notebook](solution.py).

## Learning goals

By the end of this assignment, you should be able to:

- explain the pieces of a production agent and where Agent Bricks fits;
- distinguish Agent Bricks from Genie Agents, Genie One, Databricks Apps, and older agent builders;
- choose an appropriate model, tool, identity, and state strategy for a task;
- scaffold and run an agent locally, add a governed capability, and inspect its configuration and traces;
- explain what deployment provisions, how users reach the deployed agent, and how to verify and clean up a deployment.

This assignment builds on the tool-calling agent and MLflow tracing in [topic 05](../05-agents/LESSON.md). Topic 12 focuses on the platform around that agent: managed tools and state, runtime, identity, and deployment.

## Before you start

The Agent Bricks CLI is in Beta. Check the [current CLI guide](https://docs.databricks.com/aws/en/agents/custom-agents/agent-bricks-cli) and your workspace's feature availability before starting.

For the local build, install:

- Python 3.11 or later (the generated project needs it);
- the current Databricks CLI;
- uv;
- the Agent Bricks CLI: uv tool install databricks-agentbricks.

You need a Databricks workspace profile and permission to call an approved model. Do not put tokens, .env contents, customer data, or generated credentials in notebook outputs or saved notes.

Deployment is a separate, optional exercise. It creates or updates a Databricks App and may provision managed resources and compute. Deploy only in an instructor-approved development workspace and only when the workspace owner has authorized it. If you cannot deploy, complete the local exercise and write not deployed; that is a valid result.

## 1. Place Agent Bricks in the Databricks agent landscape

Agent Bricks is Databricks' platform for developers building agents in code. Its CLI provides templates and connects an agent to Databricks-managed services. The platform is broader than the CLI: it covers tools, memory and sessions, tracing, runtime, identity, and deployment.

| Product or surface | Best fit | Relationship to this assignment |
|---|---|---|
| **Agent Bricks CLI and Agent Runtime** | A developer needs to build and deploy a custom agent in code. | The main path in this topic. The CLI currently scaffolds LangGraph and OpenAI Agents SDK templates. |
| **Genie Agents** | A team wants a low-code agent grounded in selected tables or documents. | A custom Agent Bricks agent can call a Genie Agent as a tool. |
| **Genie One** | A business user wants to ask questions and work with governed data without writing code. | A custom agent can use the Genie One MCP tool to draw on business context, when it is available and authorized. Topic 13 explores the ontology behind that context. |
| **Databricks Apps** | A team needs to host an interactive app or service. | Agent Runtime hosts new Agent Bricks deployments on Databricks Apps. Topic 14 inspects Apps separately; an Agent Bricks deployment is one specific managed app. |
| **Omnigent** | A developer wants to compose or coordinate multiple agents. | It can be used as a harness for an agent running on Agent Runtime; it is not the hosting runtime. |
| **Knowledge Assistant and Supervisor Agent** | Existing legacy deployments. | Databricks marks these earlier builders as legacy for new work. Use Genie Agents for a new low-code data agent or Agent Bricks for a custom code-first agent. |

See the official [Agent Bricks overview](https://docs.databricks.com/aws/en/agents/concepts) for current product boundaries and names.

Further viewing: the official [Agent Bricks demo](https://www.youtube.com/watch?v=etraUMrmXzE) walks the index, build, trace, evaluate, and deploy loop, and a community [hands-on CLI walkthrough](https://www.youtube.com/watch?v=HUx8qqHVebU) builds one agent across MCP, Genie, and memory end to end.

## 2. Understand the production agent

A model call alone is not an agent. An agent runs an orchestration loop: it receives a request, uses a model to decide what to do, may call a tool, inspects the result, and then answers or continues.

~~~mermaid
flowchart LR
    U[User or client] --> R[Agent Runtime on Databricks Apps]
    R --> S[Agent server]
    S --> A[Agent loop and instructions]
    A <--> M[Approved model]
    A <--> T[Tools: UC functions, MCP, Genie, Python]
    A <--> X[Run state, sessions, memory]
    A --> O[Response]
    A -. traces .-> Q[MLflow experiment]
    G[Unity Catalog and Unity Gateway permissions] -. govern .-> M
    G -. govern .-> T
    G -. govern .-> X
~~~

| Component | What it does | A design question |
|---|---|---|
| **Agent loop / framework** | Your code decides when to call the model, which tools to offer, and when to stop. | Is this one bounded tool call, or a multi-step workflow with branches and retries? |
| **Model** | Interprets the request, chooses from the available actions, and drafts the response. | Which approved model supports the task, tool calling, latency, and cost needs? |
| **Tools** | Retrieve information or perform a narrowly scoped action. | What is the smallest set of tools that can complete the task safely? |
| **State** | Holds current execution state, one conversation's history, or longer-term facts. | What must persist, for how long, and for which user or tenant? |
| **Agent server** | Presents the agent through an invocation API and manages request/run behavior. New CLI projects use DurableAgentServer by default. | Does the client need synchronous, streaming, or background responses? |
| **Agent runtime** | Hosts the server, identity, and managed compute. New Agent Bricks deployments run on Databricks Apps. | Which workspace and app identity should serve this agent? |
| **Observability and evaluation** | Records steps and measures answer quality, cost, and latency. | What evidence will show that the agent works and stays within scope? |
| **Governance** | Controls model, data, tool, and app access. | Which principal is used for each call, and what is the minimum permission it needs? |

agent.toml is the declarative configuration for Databricks-managed resources and tool bindings. It is not the agent's prompt or orchestration code. The generated project also contains the server and app configuration plus framework code; exact source filenames depend on the chosen template. CLI commands can update agent.toml; inspect the generated file instead of replacing it with a generic example.

## 3. Choose capabilities deliberately

Add only what the use case needs. Every tool expands what the agent can access or change.

| Capability | Use it for | Example |
|---|---|---|
| **Custom Python tool** | A small deterministic operation owned by the agent project. Validate inputs and call only the intended API or data object. | A read-only lookup with a fixed table allowlist. |
| **Unity Catalog function** | A governed, reusable business operation with an explicit schema and grants. | A function that returns an approved aggregate. Agent Bricks tool bindings use app identity for UC functions. |
| **Managed MCP service** | A standard interface to a Databricks capability or an approved external service. | Genie One, Genie Agent, AI Search, Databricks SQL, web search, Slack, or GitHub, depending on workspace availability and authorization. |
| **External MCP service** | A team-managed server or third-party system exposed through MCP. | Search a ticket system or a shared document store. Govern connection credentials and individual tools. |
| **Databricks Sandbox** | Run generated code in an isolated environment for analysis tasks. | A bounded data-analysis task. Sandbox isolation does not grant permission to data by itself. |
| **Memory and sessions** | Retain state when the product genuinely needs continuity. | Resume a conversation; remember an approved user preference across conversations. |

To inspect MCPs that your workspace exposes, use **agentbricks tools list --kind mcp**. A binding only describes an available tool; test a representative request and check the trace to confirm the agent actually selected and called it.

When a tool returns SQL, citations or retrieved passages, as a Genie Agent, Genie One or an AI Search retriever does, test the grounding of the answer against that evidence. For AI Search, also check the index permissions.

For unstructured knowledge from an AI Search index, Databricks recommends implementing the retriever in the agent project with AI Bridge rather than wrapping the index as a plain tool: a native retriever supports hybrid search, re-ranking, and filtering, and its traces show the retrieved chunks directly. See [connecting agents to unstructured data](https://docs.databricks.com/aws/en/agents/custom-agents/unstructured-retrieval-tools).

### Tool identity: user or app

For a deployed MCP tool, the auth setting determines whose permissions the tool uses:

| Identity | Effective permissions | Appropriate when |
|---|---|---|
| **user** | The person using the agent. | The tool should respect each caller's individual access. A deployed Databricks App must forward the signed-in user's identity. A direct bearer-token request without that user context will fail for a user-authorized tool. |
| **app** | The deployed app's service principal. | The agent should use a shared, deliberately granted set of permissions. Review and grant those permissions as you would for any service principal. |

Choose and document the identity for every data or action tool. UC function tools in the current CLI use auth = app. Do not give an agent broad access merely to make a demo work. A read-only question-answering agent should not have a write-capable tool.

### Sessions are short-lived conversation state; memory is long-lived

- A **run state** lets a durable server recover an interrupted run.
- A **session** usually stores one conversation's history so a later turn can resume it.
- **Memory** stores selected facts or preferences that can be reused across conversations.

These are different needs. Do not enable persistent memory just because a template declares a store. Inspect its generated bindings and decide whether the assignment needs them. The managed memory and sessions features are currently Beta; availability may require an administrator to enable a workspace preview. Their backing storage can incur Lakebase charges during preview. The store is the security boundary: an actor_id partitions entries but does not grant per-user access. Set actor identity from trusted application context, not from model-generated or user-supplied text. Never use memory to store secrets.

Read the current [agent memory](https://docs.databricks.com/aws/en/agents/agent-memory/managed-memory) and [agent sessions](https://docs.databricks.com/aws/en/agents/agent-memory/managed-sessions) documentation before enabling these features.

### Tracing and evaluation are part of building

The CLI template configures MLflow tracing by default. A trace records the request, model and tool steps, results, timing, token use, and cost. It lets you see whether the model chose the right tool and where a failed answer came from.
Traces of local and deployed runs go to the MLflow experiment declared under `[tracing]` in `agent.toml`; open them in the workspace's MLflow UI.

Evaluation asks whether the answer is correct, grounded in permitted evidence, complete, and safe. Begin with a small golden set of representative prompts, then score traces with a code-based check or an approved LLM judge. Use human review for consequential actions. A deployment is not evidence of quality.

Score each case with concrete questions: does the answer match the tool result or an approved source (correctness), does the returned context support every factual claim (grounding), did the agent call only the tool the request needed (tool choice), and did it refuse an out-of-scope request without a prohibited tool call (safety)? Latency and token or cost figures from the trace are operational measures and do not replace these answer-quality checks. When a trace shows a failure, add that prompt as a new evaluation case before you change the prompt or the tools, then rerun the cases and compare traces and scores.

Scorers measure different things: a request can be relevant and safe while still wandering off the approved scope, which is why one scorer can pass while another fails on the same trace. A custom LLM judge written in plain English, for example one that checks whether the answer stays on the approved catalog, catches exactly that gap, and the same scorers can run against production monitoring after deployment.

Use the [MLflow agent observability and quality guide](https://docs.databricks.com/aws/en/mlflow3/genai/agent-observability-and-quality) and [evaluation guide](https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/). Topic 05 already introduced traces; this topic asks you to use them to inspect the production-oriented agent loop.

## 4. Build and run a local project

Use an empty local directory for the scaffold. Replace the workspace URL with the host from your assigned workspace; keep the https scheme and omit angle brackets.

~~~bash
uv tool install databricks-agentbricks
databricks auth login --host "https://<workspace-url>" --profile course
agentbricks login --profile course
agentbricks init --framework langgraph my-agent
cd my-agent
agentbricks dev
~~~

course is the local profile name in this example. agentbricks login selects it as the default profile for later commands. Do not copy credentials into the project. The CLI also provides an OpenAI Agents SDK template; see **agentbricks init --help** for the current framework option.

Inspect the generated project before changing it:

- **agent.toml**: framework/server, managed memory and session declarations, tracing experiment, and any tool bindings;
- **app.yaml**: how the app starts the agent server;
- framework source: the instructions, model call, tool loop, and response construction;
- **.env** or local profile files, if present: local-only configuration; never share their contents.
- coding-agent entry points, such as AGENTS.md and CLAUDE.md, with predefined skills for the CLI's tool, MCP, server, and tracing workflows.

agentbricks dev starts a local chat UI, normally at http://localhost:8000, and uses Databricks services for model access. Use synthetic, non-sensitive prompts. Try all three:

1. A normal request the agent can answer using its allowed context.
2. A request that should invoke the tool you added. Check the trace for the tool call and its result.
3. A request for an unavailable or prohibited action. The agent should explain its limit and must not call a tool to perform that action.

Stop the local server with Ctrl+C. Record only whether these behaviors worked; omit prompt data that is private or workspace-specific.

agentbricks dev also starts a local MLflow server, so traces can be inspected without leaving the machine. Managed sessions and memory stay inactive in local development; they become available after deployment, when their Lakebase-backed stores are provisioned.

## 5. Introduce one additional capability

Start by seeing which tools the workspace makes available:

~~~bash
agentbricks tools list --kind mcp
~~~

If the Genie One MCP is available and approved for this workspace, bind it to the project:

~~~bash
agentbricks tools add mcp system.ai.genie_one_mcp --name business_context --auth user
agentbricks tools list
~~~

This adds a managed tool binding to agent.toml; it does not prove the agent used the tool. Run agentbricks dev, ask one question that needs the governed business context, then inspect the trace. Record whether it called the tool and whether the result supports the answer. If this MCP is unavailable, choose one other approved MCP from the listing or document the limitation—do not register an external service for the exercise.

The same command family also binds Unity Catalog functions and Genie Agents; every binding lands in agent.toml with its auth setting, so review the file after each tools add.

As alternatives for a real project:

- use a Unity Catalog function for a narrow, governed operation;
- use an AI Search MCP/retriever for approved unstructured knowledge;
- use a Genie Agent or Genie One when the task is an analytics question grounded in governed business context;
- use a custom Python tool when the logic is small, deterministic, and can be constrained;
- use a sandbox only when generated code execution is essential.

Do not add every capability to one agent. Choose one based on the task and write down why it is needed and which identity should run it.

## 6. Understand and optionally deploy the agent

Deployment connects three layers:

1. **Framework / harness** — your agent logic, for example LangGraph.
2. **Agent server** — the HTTP invocation API; new CLI projects use DurableAgentServer.
3. **Agent Runtime** — managed hosting on Databricks Apps.

Before deploying, review these permissions with the instructor or workspace owner:

- permission to create or update the Databricks App;
- permission to create or reuse the declared memory and session stores and the tracing experiment;
- the ability to grant the app service principal access to tools configured with auth = app;
- any additional permissions needed by resources behind a tool, such as tables behind a Genie Agent or a UC function.

Deployment grants the app identity access to resources declared directly in agent.toml; it does not infer every downstream permission. Review the app service principal's grants and the effective user permissions before exposing the URL.

#### Free Edition deployment limitation

The default `server = "agentbricks"` uses `DurableAgentServer`. Each deployment provisions a persistent, Lakebase-backed Runtime Store for invocation requests, status, events, and results. This Runtime Store is separate from the optional managed memory and session stores, so unbinding memory and sessions does not remove the Runtime Store requirement. See [Agent Runtime](https://docs.databricks.com/aws/en/agents/deploy/agent-runtime).

On Databricks Free Edition, deployment with Agent Bricks CLI 0.11.0 has been observed to fail with `Scale-to-zero must be enabled for this workspace tier`. When this occurs, the workspace is rejecting the scale-to-zero setup required by the managed runtime; repeating the deploy or unbinding memory and sessions does not address it. Record the deployment as **not deployed** and use an instructor-approved workspace tier that supports the Runtime Store.

To remain on Free Edition, a custom server is an alternative to investigate: scaffold a separate project with `agentbricks init --server custom` and give it a new deployment name. The custom server does not provision the managed Runtime Store and is foreground-only; it does not provide `DurableAgentServer`'s streaming/background invocation or durable run recovery. It also requires its own HTTP and authentication implementation, including request-user access for tools configured with `auth = "user"`. This is an architecture migration, not a deployment flag. See the [Agent Bricks CLI guide](https://docs.databricks.com/aws/en/agents/custom-agents/agent-bricks-cli).

Only after the project passes local checks and deployment is authorized, run this from the project directory:

~~~bash
agentbricks deploy my-agent
~~~

The command creates or reuses declared managed resources, configures tracing, and deploys the app. It waits until the agent can answer requests and returns a URL. The app name for this example is agent-bricks-my-agent; verify the actual name and URL in the output and workspace. The endpoint requires Databricks authentication.

Verify the deployment with:

~~~bash
agentbricks deployments get agent-bricks-my-agent
agentbricks deployments logs agent-bricks-my-agent
~~~

In the Databricks Apps UI, open the matching app and inspect its status, URL, and authorization. Test one allowed request and one refusal case through the deployed interface. Check its traces after the request. A CLI deployment creates an Agent Bricks app; it is distinct from an unrelated app you may find in the workspace.

For longer-running deployments, **agentbricks deploy my-agent --no-wait** returns before completion; then use **agentbricks deployments wait agent-bricks-my-agent**. For ongoing work, **agentbricks deployments list**, **start**, **stop**, and **delete** manage deployment lifecycle. Read **agentbricks deployments --help** before acting. Do not stop or delete a shared or instructor-owned app.

A deployment to another workspace must target that workspace deliberately, for example with the intended CLI **--profile**. Treat development and production as separate permission boundaries: re-evaluate tools and grants, use approved data, and rerun your quality checks before promotion.

For the current architecture and permission details, read [Deploy agents on Databricks](https://docs.databricks.com/aws/en/agents/deploy) and [Agent Runtime](https://docs.databricks.com/aws/en/agents/deploy/agent-runtime).

## Check your work

Your notes should show:

- which framework template you inspected and what each relevant agent.toml section declares;
- one added capability and why it belongs in the design;
- the result of the allowed, tool-using, and refusal prompts;
- one trace observation and your evaluation criteria;
- either not deployed with the reason, or a redacted <deployment-url> plus the observed status and identity model.

Do not write actual workspace URLs, app names, IDs, user identities, tool credentials, or private prompt/response text in shared notes.

## Deliverable

Submit:

1. A short architecture map: framework, model, tool(s), auth identity, state, server/runtime, and tracing.
2. A redacted excerpt of the relevant agent.toml sections. Keep enum/config values that explain the design; replace IDs, resource names, experiment paths, app names, and URLs with placeholders. Do not include .env or secrets.
3. Evidence of one successful local tool call and one refused/out-of-scope request, or the exact availability limitation.
4. A small evaluation plan with at least three cases and checks for correctness, grounding, and safe tool use.
5. The deployment result: not deployed and why, or <deployment-url>, status, and which identity the deployed tool calls use.

## Cleanup

Stop any local agentbricks dev process. Delete a deployed app only if it is yours, the instructor has authorized removal, and you have saved the required evidence. Managed memory and session stores are separate resources; remove only stores created for this exercise after confirming that no other agent uses them. Keep tokens and model credentials out of the generated project and Git history.
