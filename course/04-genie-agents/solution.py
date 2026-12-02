# Databricks notebook source
# Worked solution for Assignment 04.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 04 — worked solution
# MAGIC
# MAGIC Set the `genie_space_id` widget to the raw UUID of the topic 03 Genie Agent, then run the cells: they hold the completed `ask_genie` tool, its expected output and an example deliverable.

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
# MAGIC %md
# MAGIC Expected output: an `Answer:` block with the monthly paid revenue and a `Generated SQL:` block. On the topic 03 seed data, expect EUR 100 in January, EUR 250 in February and EUR 120 for April 2026.


# COMMAND ----------
# DBTITLE 1,Implement and call the ask_genie tool
def ask_genie(question: str, space_id: str = SPACE_ID) -> str:
    """Send an analytics question and return the answer and generated SQL.

    Args:
        question: A natural-language analytics question.
        space_id: Genie Agent ID, called space_id by the Chat mode API. Defaults to the notebook widget.

    Returns:
        The answer and SQL attachments when available.
    """
    # Trims both inputs, rejects an empty question and validates the agent ID before any request.
    question, space_id = question.strip(), space_id.strip()
    if not question:
        raise ValueError("Enter an analytics question.")
    UUID(space_id)
    # Starts a conversation; the response holds the new conversation and message.
    started = _call("POST", f"spaces/{space_id}/start-conversation", {"content": question})
    conversation, message = started["conversation"], started["message"]
    # Accepts either field name for each ID: `conversation_id` or `message_id`, else `id`.
    conversation_id = conversation.get("conversation_id") or conversation["id"]
    message_id = message.get("message_id") or message["id"]
    # Polls only that message, under the same agent ID, and returns its answer and SQL.
    path = f"spaces/{space_id}/conversations/{conversation_id}/messages/{message_id}"
    return _format_message(_poll_message(path))


print(ask_genie("What is the monthly paid revenue?", SPACE_ID))

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC - Successful API output: the `Answer:` and `Generated SQL:` blocks printed above. On the synthetic orders in topic 03, the reference SQL groups by year and month and filters to `status = 'paid'`.
# MAGIC - Completed `ask_genie`: the function in the last code cell, which validates the agent ID and uses it in both URLs.
# MAGIC - Routing document: the example answer below.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example answer to the written step
# MAGIC
# MAGIC - Decision: route structured questions such as monthly revenue to Genie. Route questions about written policy or definitions to document retrieval. A mixed question calls both tools, and the answer names the tool behind each claim.
# MAGIC - SQL for verification: `ask_genie` returns the generated SQL with its answer, and the agent shows both for review without running that SQL.
