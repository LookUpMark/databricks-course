# Databricks notebook source
# Assignment 05 — Custom agents with LangChain and MLflow.
# Builds a minimal tool-calling agent with LangGraph + traces, and logs it to MLflow.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 05 — Custom agents with LangChain and MLflow
# MAGIC
# MAGIC Build a minimal tool-calling agent, log one question to MLflow with tracing, and collect the evidence listed under Deliverable.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Environment: supported Databricks notebook compute, an approved chat model service that can call tools and the topic 03 `orders` table; your identity needs `SELECT` on `orders`, `USE SCHEMA` and `USE CATALOG`, permission to create its own experiment under `/Users/<workspace-user>/`, and access to that service.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Install the dependencies and restart Python
# MAGIC
# MAGIC 1. Run **Install agent dependencies (serverless/classic)**: it pins the LangChain stack to one compatible version set.
# MAGIC 2. Run **Restart Python after the install** and let the restart finish before you continue with the cells below.

# COMMAND ----------
# DBTITLE 1,Install agent dependencies (serverless/classic)
# MAGIC %pip install -q "langchain==1.2.10" "langgraph==1.0.10" "langgraph-prebuilt==1.0.8" "databricks-langchain==0.22.0" "mlflow[databricks]==3.18.0"
# COMMAND ----------
# DBTITLE 1,Restart Python after the install
dbutils.library.restartPython()

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Set the source and model widgets
# MAGIC
# MAGIC 1. Run **Create the source and model widgets**, then set `catalog` and `schema` to the personal schema you used in topic 03, the one that holds `orders`.
# MAGIC 2. In `chat_endpoint`, enter the exact name of the approved service: a Unity Gateway chat model that supports tool calling. Not the workspace URL, not a model-family label.
# MAGIC 3. Run **Read and validate the widget values**: a `ValueError` points at an empty widget or a bad identifier.
# MAGIC 4. No approved name at hand? Ask your administrator before going on.

# COMMAND ----------
# DBTITLE 1,Create the source and model widgets
import re

# The three inputs: the topic 03 source (`catalog`, `schema`) and the exact name of the approved chat model service.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
dbutils.widgets.text("chat_endpoint", defaultValue="")
# COMMAND ----------
# DBTITLE 1,Read and validate the widget values
# Stops the notebook when a widget is empty or malformed: no cell below may run with a missing source or model.
endpoint = dbutils.widgets.get("chat_endpoint").strip()
if not endpoint:
    raise ValueError("Enter a workspace-approved chat model serving endpoint that supports tool calling.")
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
# Only simple identifiers (letters, digits, underscores) are accepted for catalog and schema.
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set catalog and schema widgets to your pre-created writable Unity Catalog schema.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("catalog and schema must be simple Unity Catalog identifiers (letters, digits, underscores).")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — Inspect the tool
# MAGIC
# MAGIC 1. Run **Exercise 1 — a simple tool**, then read the function and its schema.
# MAGIC 2. Note the name, the description and the single argument `table`; the output is a row count returned as text.
# MAGIC 3. Find the two restrictions: only the configured topic 03 table is accepted, and the query is a fixed `COUNT(*)`.

# COMMAND ----------
# DBTITLE 1,Exercise 1 — a simple tool
from databricks_langchain import ChatDatabricks
from langchain_core.tools import tool


# Turns the function into a tool: its name, description and argument schema are exposed to the model.
@tool
def sql_lookup(table: str) -> str:
    """Return the row count of a fully-qualified Delta table.

    Args:
        table: Fully-qualified table name, e.g. ``catalog.schema.table``.

    Returns:
        str: Human-readable row count for the agent to relay.
    """
    # Access boundary: the argument must equal scratch_table (assigned in Exercise 2), or nothing is queried.
    if table != scratch_table:
        raise ValueError(f"This exercise only permits querying {scratch_table}.")
    # Fixed COUNT(*) on orders with the Spark execution identity; the argument never reaches this SQL.
    n = spark.sql(f"SELECT COUNT(*) AS n FROM `{catalog}`.`{schema}`.orders").first().n
    return f"Table {table} has {n} rows."


# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Build the agent
# MAGIC
# MAGIC 1. Run **Exercise 2 — minimal agent**.
# MAGIC 2. Find where the tool is registered: `tools=[sql_lookup]` is the only tool the agent loop can run.
# MAGIC 3. Find how the model is selected: `ChatDatabricks(model=endpoint, use_ai_gateway=True)` sends each request through Unity Gateway to the service named in `chat_endpoint`.
# MAGIC 4. Model service unavailable? Ask your workspace administrator to confirm that the service name is exact and that your Unity Catalog permissions cover it.
# MAGIC 5. Do not embed credentials in code.

# COMMAND ----------
# DBTITLE 1,Exercise 2 — minimal agent
from langchain.agents import create_agent

# The one table the tool accepts, built from the widgets: catalog.schema.orders.
scratch_table = f"{catalog}.{schema}.orders"
# Calls the chat model service named in the chat_endpoint widget through Unity Gateway.
llm = ChatDatabricks(model=endpoint, use_ai_gateway=True)
# Registers sql_lookup as the only tool of the agent loop.
agent = create_agent(llm, tools=[sql_lookup])

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Trace the expected call by hand
# MAGIC
# MAGIC Before the agent runs, write the chain you expect for the question about the number of rows in `<catalog>.<schema>.orders`: the tool request with its argument, the result the function returns, and the final response.
# MAGIC
# MAGIC **Your answer:**
# MAGIC
# MAGIC The expected chain, and what to inspect when the real one differs: LESSON.md, section "Follow the contract between model and tool".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 6 — Log one invocation to MLflow
# MAGIC
# MAGIC 1. Run **Exercise 3 — log the agent to MLflow with tracing**: it asks the row-count question, logs a run and records the trace.
# MAGIC 2. Expected answer: the `orders` table has five rows. Compare it with the trace you wrote in Step 5.
# MAGIC 3. The printed experiment path, run ID and experiment ID stay in the workspace UI; saved notes get the placeholders `<mlflow-run>` and `<trace>`.

# COMMAND ----------
# DBTITLE 1,Exercise 3 — log the agent to MLflow with tracing
import mlflow

# Sets the assignment experiment under the current user's own folder.
user = spark.sql("SELECT current_user()").first()[0]
experiment = mlflow.set_experiment(f"/Users/{user}/databricks-course-agents")
print(f"Experiment: {experiment.name}")
# LangChain autologging records the agent invocation as a trace of nested model and tool operations.
mlflow.langchain.autolog()

# The run keeps the assignment tags and the endpoint parameter; the trace is separate evidence.
with mlflow.start_run(run_name="assignment-05-react-agent") as active_run:
    mlflow.set_tag("assignment", "05-agents")
    mlflow.set_tag("tools", "sql_lookup")
    mlflow.log_param("endpoint", endpoint)
    # The example question: the agent should call sql_lookup and answer with five rows.
    result = agent.invoke(
        {"messages": [("user", f"How many rows are in {scratch_table}?")]},
        config={"configurable": {"thread_id": "assignment-05"}},
    )
    # Prints the model's answer, then the identifiers to use in the workspace UI only.
    print(result["messages"][-1].content)
    run_id = active_run.info.run_id

run = mlflow.get_run(run_id)
print(f"Run id: {run_id}")
print(f"Experiment id: {run.info.experiment_id}")
print("Open the experiment in Machine Learning → Experiments and select Traces.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 7 — Inspect the trace and the run
# MAGIC
# MAGIC 1. Open **Machine Learning → Experiments**.
# MAGIC 2. Open the experiment at the path printed by the logging cell, then select **Traces**.
# MAGIC 3. Expand the spans of the invocation.
# MAGIC 4. Read the spans in order: model call, `sql_lookup` tool call with its arguments and result, final response.
# MAGIC 5. Find the run by its printed run ID; check that it sits in this experiment and note its tags and `endpoint` parameter.
# MAGIC 6. No tool span, or no model service? Note which dependency you checked and where the evidence stopped.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 8 — Optional: inspect a logged model URI
# MAGIC
# MAGIC Skip this step unless you separately logged a deployable agent artifact.
# MAGIC
# MAGIC 1. Inspect its model URI: the real one stays in the workspace, `<model-uri>` goes into saved notes.
# MAGIC 2. Registering a model is optional and needs privileges on models in Unity Catalog.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 9 — Exercise 4 — deployment and evaluation design
# MAGIC
# MAGIC Nothing to run or deploy.
# MAGIC
# MAGIC - Evaluation set: the allowed row-count question; a count request for a different table; a request that needs no count tool. For each: what the tool should do, and what the answer should say.
# MAGIC - Deployment plan: tools, prompt constraints, evaluation criteria, how the tool reaches its data outside a notebook, and how you would test a future deployment.
# MAGIC
# MAGIC **Your answer:**
# MAGIC
# MAGIC Details: LESSON.md, sections "Read traces and form an evaluation set" and "Plan the deployment boundary".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Keep the notebook outputs in the workspace, and record:
# MAGIC
# MAGIC - The run and the trace, written as the placeholders `<mlflow-run>` and `<trace>`.
# MAGIC - Trace evidence: the model call, the `sql_lookup` tool call with its arguments and result, the final response.
# MAGIC - One tool-grounded question and answer.
# MAGIC - Your production plan: tools, prompt constraints, evaluation criteria.
# MAGIC - A model URI as `<model-uri>`, only if you logged a deployable artifact (Step 8).
# MAGIC
# MAGIC Real IDs never leave the workspace.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the run and the trace until the deliverable is recorded. Delete only the assignment experiment you created, once you no longer need its evidence.
