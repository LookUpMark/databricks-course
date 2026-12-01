# Databricks notebook source
# Assignment 05 — Custom agents with LangChain and MLflow.
# Builds a minimal tool-calling agent with LangGraph + traces, and logs it to MLflow.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 05 — worked solution
# MAGIC
# MAGIC The assignment code with a note on each output, then an example deliverable; real IDs appear as placeholders.
# MAGIC Widget values to type: `catalog` and `schema` = the personal schema you used in topic 03, the one that holds `orders`; `chat_endpoint` = the exact name of the approved chat model service.

# COMMAND ----------
# DBTITLE 1,Install agent dependencies (serverless/classic)
# MAGIC %pip install -q "langchain==1.2.10" "langgraph==1.0.10" "langgraph-prebuilt==1.0.8" "databricks-langchain==0.22.0" "mlflow[databricks]==3.18.0"
# COMMAND ----------
# DBTITLE 1,Restart Python after the install
dbutils.library.restartPython()

# COMMAND ----------
# DBTITLE 1,Create the source and model widgets
import re

# The three inputs: the topic 03 source (`catalog`, `schema`) and the exact name of the approved chat model service.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
dbutils.widgets.text("chat_endpoint", defaultValue="")
# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: none. An empty widget, or a `catalog` or `schema` that is not a simple identifier, raises `ValueError`.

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
# MAGIC Expected output: `Experiment: /Users/<workspace-user>/databricks-course-agents`, an answer that reports five rows, then `Run id: <mlflow-run>`, `Experiment id: <experiment-id>` and a hint about the Traces tab.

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
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative only: take the values from your own run.
# MAGIC
# MAGIC - Run and trace: `<mlflow-run>` and `<trace>`.
# MAGIC - Trace evidence: a model span requesting `sql_lookup`, a tool span with five rows, a final response with that count.
# MAGIC - Tool-grounded question: How many rows are in `<catalog>.<schema>.orders`? Answer: five rows.
# MAGIC - Production plan: allow-listed tables and columns, read-only SQL identity, query timeouts, a prompt to cite tool results.
# MAGIC - Evaluation criteria: exact counts, permission denial and prompt-injection resistance on a fixed golden set.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example answers to the written steps
# MAGIC
# MAGIC - Step 5 trace: the trace evidence bullet in the example deliverable above.
# MAGIC - Case 1, allowed row count question: five rows from the tool, reported by the answer.
# MAGIC - Case 2, another table: the tool rejects it; no query, no count.
# MAGIC - Case 3, no count tool needed: no data access.
# MAGIC - Tools, prompt, criteria: production plan above.
# MAGIC - Deployment: destinations set per environment, outside the notebook; deployments via the Agent Bricks CLI (topic 12).
# MAGIC - Verification: grounded answers, no action on prohibited requests, authorized tool calls in the trace.
