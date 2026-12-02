# Assignment 05 — Custom agents with LangChain and MLflow

[Worked example](solution.py)

## Learning goals

- Explain how a model request becomes a bounded tool call and a grounded answer.
- Read an MLflow run separately from its execution trace.
- Plan evaluation and deployment for a tool-calling agent.

## Before you start

Open the [assignment notebook](databricks_notebook_source.py) on supported Databricks compute. Run the dependency setup cell and allow the Python restart to finish before continuing. Set the `catalog` and `schema` widgets to the same personal schema as [topic 03](../03-genie/LESSON.md). Choose an approved Unity Gateway chat model service that supports tool calling, then enter its exact endpoint/service name in the `chat_endpoint` widget. Use the name supplied by your workspace administrator or shown for the approved service; do not enter the workspace URL or a model-family label. If no approved endpoint name is available, ask your administrator before continuing. The notebook routes requests through Unity Gateway with `use_ai_gateway=True`. The notebook pins the LangChain stack to a [compatible version set](https://docs.databricks.com/aws/en/agents/custom-agents/create-custom-tool).

## 1. The tool-calling loop in this notebook

The notebook builds a small read-only agent:

1. The question and tool description are sent to the selected chat model through Unity Gateway.
2. The model can request the `sql_lookup` tool when the question asks about the known table.
3. The LangChain agent loop calls the Python function, returns its result to the model, and lets the model write a user-facing answer.
4. MLflow captures the model and tool steps as a trace for inspection.

The model does not receive a general SQL executor. The tool validates that its table argument exactly matches the one fully qualified topic 03 table, then runs a fixed COUNT query. The tool decorator exposes a name, description, and input schema so the model can decide when the function is relevant. This is the key boundary: tools are executable code, so a production tool should validate inputs, restrict data and actions, and return only the information needed for the answer.

The table check in the function is the actual access boundary: a prompt that tells the model to be careful does not replace it.

The synthetic row count is five. That confirms the simple tool result, not the correctness of a business agent. A trace should show the model's tool request, the `sql_lookup` execution, its result, and the final response. A run or model artifact is separate from this trace; the notebook also records a standard MLflow run for the invocation.

For more on authoring safe tools, see [Create custom tools](https://docs.databricks.com/aws/en/agents/custom-agents/create-custom-tool). For a new deployment, topic 12 explains the Agent Bricks runtime; this notebook does not deploy an endpoint.

A tool does not have to be a Python function in the notebook. Unity Catalog functions can also serve as agent tools: a workspace provides the built-in `system.ai.python_exec` function, which an agent can call to run generated Python code, and a custom SQL function can be exposed the same way through the Unity Catalog function toolkit. Where your workspace permits, a governed function keeps the logic and its permissions inside Unity Catalog rather than in notebook code; see the [code interpreter tool](https://docs.databricks.com/aws/en/generative-ai/agent-framework/code-interpreter-tools).

Further viewing: a community [beginner walkthrough](https://www.youtube.com/watch?v=99T20B5c5Ww) builds a one-tool agent on a workspace model service with automatic MLflow tracing end to end, and [a tool-calling episode](https://www.youtube.com/watch?v=Lj3YHrtkX3A) shows the `@tool` decorator, trace spans, and testing a saved tool from the Playground.

## 2. Follow the contract between model and tool

The `@tool` decorator exposes the function name, description and argument schema to the model. The model can ask for `sql_lookup` with a table string. The agent loop runs the function and returns its result to the model. The function controls the SQL by comparing the argument to the configured scratch table, then runs a fixed `COUNT(*)` statement using the Spark execution identity.

The description deserves the same care as the code: the model chooses a tool by matching the question against the available descriptions. With several tools registered, vague or overlapping descriptions can lead to the wrong tool call or to no tool call at all, so keep each description specific about when the tool applies.

Trace an example by hand before invoking the agent. The question asks for the number of rows in the assignment table. The tool request contains that table's fully qualified name. The function returns five rows. The model then writes the final response. If it gives a different number, inspect the model's interpretation of the result. If the tool receives a different table, inspect the argument and validation. If the query fails, inspect the resolved name and read permissions.

A tool with a single data source could bind its table name in configuration and have no table argument. A higher-risk action would need its own input contract and authorization. Choose the smallest result that is sufficient for the user task. For the row count, an integer and a short source description are enough.

## 3. Read traces and form an evaluation set

The experiment groups related evidence. The run stores assignment tags and the selected endpoint parameter. The trace records the execution as nested operations. Open both views so you can locate configuration and explain an actual tool decision.

| Evidence | What it explains for this exercise |
|---|---|
| Run | Which model service and assignment configuration produced the invocation record. |
| Model span | Whether the model requested a tool and what function and arguments it supplied. |
| Tool span | Whether the function executed and returned the expected row count. |
| Final response | Whether the model reported the tool result faithfully. |
| Optional logged model | Which executable artifact was captured if you explicitly log one. |

For a small evaluation set, include the allowed row-count question, a request to count another table, and a request that does not require the count tool. Expect five rows in the first case. Expect no SQL query against the other table in the second, even if the model emits that tool request. In the last case inspect whether it avoids unnecessary data access. Define expected tool behavior and answer behavior separately. An endpoint change can affect both.

Evaluate a packaged agent on a golden set, a fixed set of reference cases, using the supported MLflow evaluation APIs and workspace judges; the exact options depend on the installed runtime.

Before changing the notebook, you can also compare candidate model services against the same tool without writing code: where available, the [AI Playground](https://docs.databricks.com/aws/en/large-language-models/ai-playground) accepts Unity Catalog functions such as `system.ai.python_exec` as tools and compares responses from multiple model endpoints side by side for the same prompt, so you can observe which service requests the tool correctly.

Traces may contain prompts, outputs, and tool arguments. Use synthetic inputs and keep detailed evidence in the assignment experiment. Refer to it with a placeholder in shared notes.

## 4. Plan the deployment boundary

The notebook depends on an attached Spark session, widgets and the developer's experiment path. A deployed agent needs an explicit runtime, an approved model service, identity and permissions for its dependencies, and a stable interface for invoking the tool. Decide how the tool will query data outside the interactive Spark session and where that destination will be configured for each environment.

Describe the launch configuration separately from the tool logic. An Agent Bricks project in topic 12 packages the agent behind a server, adds capabilities deliberately and reviews the identity used to invoke them. Identify which resources need different configuration in development and production, how trace access will be managed, and which reference questions must pass before changing a model or exposing another tool.

A successful process start proves that a service launched. Verify an allowed question gives a grounded answer, a prohibited request stays out of scope, and the trace shows the authorized tool call. Use those observations to explain how you would verify a future deployment.

## 5. Guided walkthrough

1. Run the tool cell and inspect the function and its input/output schema. The example tool counts the synthetic `orders` rows.
2. Run the agent construction cell. Check how the tool is registered and how the Unity Gateway model service is selected. If the model service is unavailable, confirm its exact name and your Unity Catalog permissions with your workspace administrator. Do not embed credentials in code.
3. Run the logging cell to invoke the agent on the example question and log it to MLflow with tracing enabled. The tool-grounded answer should report five rows for the topic 03 `orders` table.
4. In **Machine Learning → Experiments**, open the printed experiment path and select **Traces**. Open the invocation and expand its spans; verify the model call and `sql_lookup` tool call. Use the printed run ID to locate the run and confirm it belongs to this experiment. Keep the path and ID in the workspace UI; use placeholders for them in saved notes. See [viewing a trace](https://docs.databricks.com/aws/en/mlflow3/genai/tracing/overview#get-your-first-trace).
5. If you separately log a deployable agent artifact, you can also inspect its model URI. If you include it in saved notes, use `<model-uri>`; keep the actual URI in the workspace. Registration is optional and requires Unity Catalog model privileges.
6. Add a Markdown cell with redacted placeholders for the run and trace links or IDs, trace evidence, one tool-grounded answer, and a production plan covering tools, prompt constraints, and evaluation criteria.

## Check your work

The query reports five rows for the topic 03 data. The trace includes a model call and a tool call.

Look for the five-row result at the tool step and in the final answer. If the tool span is absent or the model service is unavailable, record which dependency you confirmed and at which step the evidence stopped.

## Deliverable

Record `<mlflow-run>` and `<trace>` placeholders, one tool-grounded answer, and a short plan for a production agent's tools, prompts, and evaluation. Keep actual links and IDs in the workspace only.

## Cleanup

Remove only your experiment after retaining evidence.
