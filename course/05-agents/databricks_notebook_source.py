# Databricks notebook source
# Assignment 05 — Custom agents with LangChain and MLflow.
# Builds a minimal tool-calling agent with LangGraph + traces, and logs it to MLflow.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 05 — Agents
# MAGIC
# MAGIC **Goal**: build, trace and log a minimal tool-calling agent and inspect its LangChain/LangGraph traces in MLflow.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Explain how a model request becomes a bounded tool call and a grounded answer.
# MAGIC - Read an MLflow run separately from its execution trace.
# MAGIC - Plan evaluation and deployment for a tool-calling agent.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Use the topic 03 `orders` table and an approved, tool-capable Unity Gateway model. Enter the `catalog`, `schema`, and `chat_endpoint` values. Run the dependency installation and Python restart before setup. Confirm the identity can read `orders` and log to your experiment.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Follow the contract between model and tool
# MAGIC
# MAGIC The `@tool` decorator exposes the function name, description and argument schema to the model. The model can ask for `sql_lookup` with a table string. The agent loop runs the function and returns its result to the model. The function controls the SQL by comparing the argument to the configured scratch table, then runs a fixed `COUNT(*)` statement using the Spark execution identity.
# MAGIC
# MAGIC Trace an example by hand before invoking the agent. The question asks for the number of rows in the assignment table. The tool request contains that table's fully qualified name. The function returns five rows. The model then writes the final response. If it gives a different number, inspect the model's interpretation of the result. If the tool receives a different table, inspect the argument and validation. If the query fails, inspect the resolved name and read permissions.
# MAGIC
# MAGIC A tool with a single data source could bind its table name in configuration and have no table argument. A higher-risk action would need its own input contract and authorization. Choose the smallest result that is sufficient for the user task. For the row count, an integer and a short source description are enough.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Read traces and form an evaluation set
# MAGIC
# MAGIC The experiment groups related evidence. The run stores assignment tags and the selected endpoint parameter. The trace records the execution as nested operations. Open both views so you can locate configuration and explain an actual tool decision.
# MAGIC
# MAGIC | Evidence | What it explains for this exercise |
# MAGIC |---|---|
# MAGIC | Run | Which model service and assignment configuration produced the invocation record. |
# MAGIC | Model span | Whether the model requested a tool and what function and arguments it supplied. |
# MAGIC | Tool span | Whether the function executed and returned the expected row count. |
# MAGIC | Final response | Whether the model reported the tool result faithfully. |
# MAGIC | Optional logged model | Which executable artifact was captured if you explicitly log one. |
# MAGIC
# MAGIC For a small evaluation set, include the allowed row-count question, a request to count another table, and a request that does not require the count tool. Expect five rows in the first case. Expect no SQL query against the other table in the second, even if the model emits that tool request. In the last case inspect whether it avoids unnecessary data access. Define expected tool behavior and answer behavior separately. An endpoint change can affect both.
# MAGIC
# MAGIC Traces may contain prompts, outputs, and tool arguments. Use synthetic inputs and keep detailed evidence in the assignment experiment. Refer to it with a placeholder in shared notes.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Plan the deployment boundary
# MAGIC
# MAGIC The notebook depends on an attached Spark session, widgets and the developer's experiment path. A deployed agent needs an explicit runtime, an approved model service, identity and permissions for its dependencies, and a stable interface for invoking the tool. Decide how the tool will query data outside the interactive Spark session and where that destination will be configured for each environment.
# MAGIC
# MAGIC Describe the launch configuration separately from the tool logic. An Agent Bricks project in topic 12 packages the agent behind a server, adds capabilities deliberately and reviews the identity used to invoke them. Identify which resources need different configuration in development and production, how trace access will be managed, and which reference questions must pass before changing a model or exposing another tool.
# MAGIC
# MAGIC A successful process start proves that a service launched. Verify an allowed question gives a grounded answer, a prohibited request stays out of scope, and the trace shows the authorized tool call. Use those observations to explain how you would verify a future deployment.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Install the dependencies, wait for the restart, and fill the source and model widgets. The model value is the exact approved service name.
# MAGIC 2. Run the tool and agent cells. Identify where the allowed source and fixed SQL are enforced. The expected table is `<catalog>.<schema>.orders`.
# MAGIC 3. Run the logging cell. Verify the answer reports five rows. In **Machine Learning → Experiments**, open the printed experiment and select **Traces**.
# MAGIC 4. Inspect the model request, tool arguments, tool result and final response in order. Locate the corresponding run using the printed run ID and identify its tags and endpoint parameter.
# MAGIC 5. Draft the three evaluation cases and a deployment plan that accounts for how the tool reaches its data outside a notebook runtime.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Agent loop and tool boundary
# MAGIC
# MAGIC The model receives a question and a description/schema for sql_lookup. It may request that
# MAGIC function; LangChain executes it, returns the result to the model, and the model writes the
# MAGIC final response. The model does not get arbitrary SQL access in this exercise.
# MAGIC
# MAGIC The tool accepts a table name only to demonstrate a tool input. The function checks it
# MAGIC against the one expected topic 03 table, then runs a fixed COUNT query. This allowlist is
# MAGIC the actual access boundary; a prompt that says “be careful” would not replace it.
# MAGIC
# MAGIC The MLflow run stores experiment evidence. LangChain autologging captures the agent trace,
# MAGIC including model and tool spans, so you can inspect not just the final answer but how it was
# MAGIC produced. The five-row result validates the synthetic exercise only, not a production agent.

# COMMAND ----------
# DBTITLE 1,Install agent dependencies (serverless/classic)
# MAGIC %pip install -q "langchain==1.2.10" "langgraph==1.0.10" "langgraph-prebuilt==1.0.8" "databricks-langchain==0.22.0" "mlflow[databricks]==3.18.0"
# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------
import re

dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
dbutils.widgets.text("chat_endpoint", defaultValue="")
# COMMAND ----------

endpoint = dbutils.widgets.get("chat_endpoint").strip()
if not endpoint:
    raise ValueError("Enter a workspace-approved chat model serving endpoint that supports tool calling.")
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set catalog and schema widgets to your pre-created writable Unity Catalog schema.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("catalog and schema must be simple Unity Catalog identifiers (letters, digits, underscores).")

# COMMAND ----------
# DBTITLE 1,Exercise 1 — a simple tool
from databricks_langchain import ChatDatabricks
from langchain_core.tools import tool


@tool
def sql_lookup(table: str) -> str:
    """Return the row count of a fully-qualified Delta table.

    Args:
        table: Fully-qualified table name, e.g. ``catalog.schema.table``.

    Returns:
        str: Human-readable row count for the agent to relay.
    """
    if table != scratch_table:
        raise ValueError(f"This exercise only permits querying {scratch_table}.")
    n = spark.sql(f"SELECT COUNT(*) AS n FROM `{catalog}`.`{schema}`.orders").first().n
    return f"Table {table} has {n} rows."


# COMMAND ----------
# DBTITLE 1,Exercise 2 — minimal agent
from langchain.agents import create_agent

scratch_table = f"{catalog}.{schema}.orders"
llm = ChatDatabricks(model=endpoint, use_ai_gateway=True)
agent = create_agent(llm, tools=[sql_lookup])

# COMMAND ----------
# DBTITLE 1,Exercise 3 — log the agent to MLflow with tracing
import mlflow

user = spark.sql("SELECT current_user()").first()[0]
experiment = mlflow.set_experiment(f"/Users/{user}/databricks-course-agents")
print(f"Experiment: {experiment.name}")
mlflow.langchain.autolog()

with mlflow.start_run(run_name="assignment-05-react-agent") as active_run:
    mlflow.set_tag("assignment", "05-agents")
    mlflow.set_tag("tools", "sql_lookup")
    mlflow.log_param("endpoint", endpoint)
    result = agent.invoke(
        {"messages": [("user", f"How many rows are in {scratch_table}?")]},
        config={"configurable": {"thread_id": "assignment-05"}},
    )
    print(result["messages"][-1].content)
    run_id = active_run.info.run_id

run = mlflow.get_run(run_id)
print(f"Run id: {run_id}")
print(f"Experiment id: {run.info.experiment_id}")
print("Open the experiment in Machine Learning → Experiments and select Traces.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Exercise 4 — deployment and evaluation design
# MAGIC
# MAGIC - This example logs a run and agent traces. Use them to verify the model's call to the SQL tool.
# MAGIC - For a new deployment, use the Agent Bricks CLI and Agent Runtime described in topic 12.
# MAGIC - Evaluate a packaged agent on a golden set using supported MLflow evaluation
# MAGIC   APIs and workspace judges; exact options depend on the installed runtime.
# MAGIC

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Look for the five-row result at the tool step and in the final answer. If the tool span is absent or the model service is unavailable, record which dependency you confirmed and at which step the evidence stopped.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC In a Markdown cell, record redacted placeholders for the MLflow run and trace links or IDs, and one
# MAGIC tool-grounded question and answer. Add a short production plan covering tools, prompts, and
# MAGIC evaluation criteria. Include a model URI only if you separately logged a deployable artifact.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the run and trace until the deliverable is saved. Remove your own assignment experiment if you no longer need its evidence.
