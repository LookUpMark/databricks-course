# Assignment 05 — Custom agents with LangChain and MLflow

## Before you start
Open the [assignment notebook](databricks_notebook_source.py) on supported Databricks compute. Run the dependency setup cell and allow the Python restart to finish before continuing. Set the `catalog` and `schema` widgets to the same personal schema as [topic 03](../03-genie/LESSON.md). Choose an approved Unity Gateway chat model service that supports tool calling, then enter its exact endpoint/service name in the `chat_endpoint` widget. Use the name supplied by your workspace administrator or shown for the approved service; do not enter the workspace URL or a model-family label. If no approved endpoint name is available, ask your administrator before continuing. The notebook routes requests through Unity Gateway with `use_ai_gateway=True`. The notebook pins the LangChain stack to a [compatible version set](https://docs.databricks.com/aws/en/agents/custom-agents/create-custom-tool).

## The tool-calling loop in this notebook

The notebook builds a small read-only agent:

1. The question and tool description are sent to the selected chat model through Unity Gateway.
2. The model can request the sql_lookup tool when the question asks about the known table.
3. The LangChain agent loop calls the Python function, returns its result to the model, and lets the model write a user-facing answer.
4. MLflow captures the model and tool steps as a trace for inspection.

The model does not receive a general SQL executor. The tool validates that its table argument exactly matches the one fully qualified topic 03 table, then runs a fixed COUNT query. The tool decorator exposes a name, description, and input schema so the model can decide when the function is relevant. This is the key boundary: tools are executable code, so a production tool should validate inputs, restrict data and actions, and return only the information needed for the answer.

The synthetic row count is five. That confirms the simple tool result, not the correctness of a business agent. A trace should show the model's tool request, the sql_lookup execution, its result, and the final response. A run or model artifact is separate from this trace; the notebook also records a standard MLflow run for the invocation.

For more on authoring safe tools, see [Create custom tools](https://docs.databricks.com/aws/en/agents/custom-agents/create-custom-tool). For a new deployment, topic 12 explains the Agent Bricks runtime; this notebook does not deploy an endpoint.

## Walkthrough
1. Run the tool cell and inspect the function and its input/output schema. The example tool counts the synthetic `orders` rows.
2. Run the agent construction cell. Check how the tool is registered and how the Unity Gateway model service is selected. If the model service is unavailable, confirm its exact name and your Unity Catalog permissions with your workspace administrator. Do not embed credentials in code.
3. Run the logging cell to invoke the agent on the example question and log it to MLflow with tracing enabled. The tool-grounded answer should report five rows for the topic 03 `orders` table.
4. In **Machine Learning → Experiments**, open the printed experiment path and select **Traces**. Open the invocation and expand its spans; verify the model call and `sql_lookup` tool call. Use the printed run ID to locate the run and confirm it belongs to this experiment. Keep the path and ID in the workspace UI; use placeholders for them in saved notes. See [viewing a trace](https://docs.databricks.com/aws/en/mlflow3/genai/tracing/overview#get-your-first-trace).
5. If you separately log a deployable agent artifact, you can also inspect its model URI. If you include it in saved notes, use `<model-uri>`; keep the actual URI in the workspace. Registration is optional and requires Unity Catalog model privileges.
6. Add a Markdown cell with redacted placeholders for the run and trace links or IDs, trace evidence, one tool-grounded answer, and a production plan covering tools, prompt constraints, and evaluation criteria.

## Check your work
The query reports five rows for the topic 03 data. The trace includes a model call and a tool call.

## Deliverable
Record `<mlflow-run>` and `<trace>` placeholders, one tool-grounded answer, and a short plan for a production agent's tools, prompts, and evaluation. Keep actual links and IDs in the workspace only.

## Worked solution
See [solution.py](solution.py) for a complete example with a redacted deliverable. Keep actual experiment links and IDs in the workspace only.

## Access, expected result, and cleanup
Use a supported Databricks notebook runtime with the required agent packages and an enabled Unity Gateway chat model service that supports tool calling. The identity needs `USE CATALOG`, `USE SCHEMA`, and `SELECT` for `orders`, permission to execute the model service, and permission to create an MLflow experiment under its own `/Users/<current-user>/` folder. Run cells top to bottom; expect a tool-grounded row count and an MLflow run. In **Machine Learning → Experiments**, select **Traces** on the experiment and inspect the spans. Remove only your experiment after retaining evidence. LangChain autologging captures traces in this lab. For a new deployment, use the [Agent Bricks CLI and Agent Runtime](../12-agent-bricks/LESSON.md).
