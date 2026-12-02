# Databricks notebook source
# Assignment 04 — Genie as an Agent Tool.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 04 — Genie as an Agent Tool
# MAGIC
# MAGIC Ask the topic 03 Genie Agent one question from Python, wrap that call in the `ask_genie` tool, and sketch an agent that sends each question to Genie or to a RAG retriever.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Required: the raw ID (UUID) of the topic 03 Genie Agent, and an identity with `CAN VIEW` on that agent and `SELECT` on its data.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Enter the Genie Agent ID
# MAGIC
# MAGIC 1. Run **Create the genie_space_id widget**.
# MAGIC 2. Copy the raw ID (UUID) of the topic 03 Genie Agent from its workspace URL or its settings page.
# MAGIC 3. Paste only that ID into the `genie_space_id` widget at the top of the notebook. The braces in `/spaces/{space_id}/...` are notation, not part of the ID.
# MAGIC 4. Run **Read the genie_space_id widget**: it keeps the trimmed ID in `SPACE_ID`, which every API path below uses.

# COMMAND ----------
# DBTITLE 1,Create the genie_space_id widget
import time
from uuid import UUID

import requests
from databricks.sdk import WorkspaceClient

# Creates the `genie_space_id` widget with an empty default; enter the raw UUID of the topic 03 Genie Agent there.
dbutils.widgets.text("genie_space_id", "")
# COMMAND ----------
# DBTITLE 1,Read the genie_space_id widget
# Read on every run: the trimmed widget value is the agent ID used in the API paths below.
SPACE_ID = dbutils.widgets.get("genie_space_id").strip()

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Ask the sample question
# MAGIC
# MAGIC 1. Run **Authenticate the HTTP client** (no output), then **Ask about monthly paid revenue**: it polls the message until `COMPLETED` and prints the answer with its SQL.
# MAGIC 2. Trace the IDs: `conversation_id` and `message_id` come from the start response; the message path adds the same agent ID.
# MAGIC 3. Expect the topic 03 figures: EUR 100 for January, EUR 250 for February and EUR 120 for April 2026, with SQL filtered to `status = 'paid'`. Keep the output.
# MAGIC
# MAGIC Timeouts and missing attachments: LESSON.md, section "Make the tool result explicit about evidence".

# COMMAND ----------
# DBTITLE 1,Authenticate the HTTP client
# The SDK client supplies the workspace host and the authentication headers that `_call` attaches to each request.
WORKSPACE = WorkspaceClient()
HOST = WORKSPACE.config.host.rstrip("/")
SESSION = requests.Session()


def _call(method: str, path: str, payload: dict | None = None, timeout: float = 20) -> dict:
    """Send an authenticated Genie API request and decode the response."""
    # Sends to `<host>/api/2.0/genie/<path>` with the SDK authentication headers; an HTTP error status raises.
    response = SESSION.request(
        method,
        f"{HOST}/api/2.0/genie/{path}",
        headers=WORKSPACE.config.authenticate(),
        json=payload,
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def _poll_message(path: str, timeout: float = 90) -> dict:
    """Wait for a completed Genie message or report a failure or timeout."""
    # A poll waits at most 20 seconds and never past the deadline; the pause between polls is at most two seconds.
    deadline = time.monotonic() + timeout
    while (remaining := deadline - time.monotonic()) > 0:
        message = _call("GET", path, timeout=min(20, remaining))
        status = message.get("status")
        if status == "COMPLETED":
            return message
        if status in {"FAILED", "CANCELLED", "QUERY_RESULT_EXPIRED"}:
            raise RuntimeError(f"Genie ended with {status}. Open the Genie conversation to inspect its details.")
        time.sleep(max(0, min(2, deadline - time.monotonic())))
    raise TimeoutError(f"Genie did not complete within {timeout:g} seconds.")


def _format_message(message: dict) -> str:
    """Extract the answer and generated SQL from Genie attachments."""
    # A missing text or SQL attachment stays visible through its fallback line.
    attachments = message.get("attachments") or []
    answers = [(item.get("text") or {}).get("content") for item in attachments]
    queries = [(item.get("query") or {}).get("query") for item in attachments]
    answer = "\n".join(filter(None, answers)) or "(No text attachment returned.)"
    sql = "\n\n".join(filter(None, queries)) or "(No SQL attachment returned.)"
    return f"Answer:\n{answer}\n\nGenerated SQL:\n{sql}"


# COMMAND ----------
# DBTITLE 1,Ask about monthly paid revenue
# Rejects an invalid agent ID before any request is sent.
UUID(SPACE_ID)
# Starts a conversation; the response holds the new conversation and message.
started = _call("POST", f"spaces/{SPACE_ID}/start-conversation", {"content": "What is the monthly paid revenue?"})
conversation, message = started["conversation"], started["message"]
# Accepts either field name for each ID: `conversation_id` or `message_id`, else `id`.
conversation_id = conversation.get("conversation_id") or conversation["id"]
message_id = message.get("message_id") or message["id"]
# Polls only that message, under the same agent ID, then prints its answer and SQL.
path = f"spaces/{SPACE_ID}/conversations/{conversation_id}/messages/{message_id}"
print(_format_message(_poll_message(path)))

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — If the request fails
# MAGIC
# MAGIC 1. A `FAILED` status or a poll timeout is an error: read the error, and retry only once its cause is fixed.
# MAGIC 2. Check the agent ID in the widget, the workspace host of the SDK client, and your permission to use the agent.
# MAGIC 3. If your compute cannot authenticate through the SDK, move to workspace-approved compute, or note the limitation and study the code and the reference answer in `solution.py`.
# MAGIC
# MAGIC Duplicate conversations on retry: LESSON.md, section "Make the tool result explicit about evidence".
# MAGIC
# MAGIC Do not print or paste any credential while you investigate.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Implement the ask_genie tool
# MAGIC
# MAGIC In **Exercise — implement the ask_genie tool**, replace `raise NotImplementedError` with the request, poll and format flow of the previous cells, driven by the two arguments:
# MAGIC
# MAGIC 1. Trim `question` and `space_id`, and validate the ID with `UUID`.
# MAGIC 2. Start the conversation, then build the message URL with that same `space_id`.
# MAGIC 3. Wait for that message to complete, then return the formatted answer and SQL attachments.
# MAGIC 4. Test it from a new cell, then compare your function with `solution.py`:
# MAGIC
# MAGIC ```python
# MAGIC ask_genie("What is the monthly paid revenue?")
# MAGIC ```


# COMMAND ----------
# DBTITLE 1,Exercise — implement the ask_genie tool
def ask_genie(question: str, space_id: str = SPACE_ID) -> str:
    """Send an analytics question and return the answer and generated SQL.

    Args:
        question: A natural-language analytics question.
        space_id: The space identifier for both the conversation and message calls.

    Returns:
        The answer and SQL attachments when available.
    """
    raise NotImplementedError("Generalize the guided cell to take a question and a space ID.")


# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Sketch an agent with two tools
# MAGIC
# MAGIC Sketch one agent with two tools: `ask_genie` for analytical questions, and a RAG retriever for document questions. Write down:
# MAGIC
# MAGIC 1. How the agent picks the tool to call, also for a mixed question such as monthly revenue plus the refund policy.
# MAGIC 2. How it presents the generated SQL so that a reviewer can verify the Genie answer.
# MAGIC
# MAGIC Constraint for the sketch: the agent shows that SQL for review and never runs it or writes data on its own.
# MAGIC
# MAGIC **Your answer:**

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Keep the notebook outputs in the workspace, and record:
# MAGIC
# MAGIC - The output of **Ask about monthly paid revenue**: the answer and its generated SQL, with the `status = 'paid'` filter visible.
# MAGIC - Your completed `ask_genie`.
# MAGIC - The routing sketch from Step 5.
# MAGIC
# MAGIC When the request fails, note down the first permission, authentication or availability problem you met, in place of the output. Keep the agent ID and every credential out of shared notes.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Every question creates a conversation on the Genie Agent: delete the conversation in the Genie UI once it is no longer needed.
# MAGIC
# MAGIC The agent itself goes last: remove it only as its owner, once you no longer need it. Keep the topic 03 `orders` table, which later assignments use.
