# Databricks notebook source

# MAGIC %md
# MAGIC # Assignment 04 — Genie as an agent tool
# MAGIC
# MAGIC Use the Genie Agent from topic 03. The Chat mode API retains its `/spaces/{space_id}` path, so set the agent ID in the `genie_space_id` widget.

# MAGIC %md
# MAGIC ## What the API cell does
# MAGIC
# MAGIC The Chat mode endpoint uses the legacy space_id naming. The first request creates a
# MAGIC conversation and message; the next request reads that message until it reaches a terminal
# MAGIC status. A completed message can contain several attachments, including answer text and SQL,
# MAGIC and some responses may omit one of them.
# MAGIC
# MAGIC The notebook uses WorkspaceClient authentication, a bounded timeout, and a two-second
# MAGIC polling interval. The timeout is a client decision; it does not mean the remote query was
# MAGIC cancelled. Production clients should also handle transient errors and use bounded backoff.
# MAGIC The separate Agent mode API streams a multi-step response; this exercise calls Chat mode to
# MAGIC inspect one structured-data query.
# MAGIC
# MAGIC When this capability is wrapped in a larger agent, route structured analytics questions to
# MAGIC Genie and document questions to an approved RAG retriever. Keep the returned SQL and source
# MAGIC evidence available for review, and do not let a natural-language answer trigger writes.

# COMMAND ----------

import time
from uuid import UUID

import requests
from databricks.sdk import WorkspaceClient

dbutils.widgets.text("genie_space_id", "")
# COMMAND ----------

SPACE_ID = dbutils.widgets.get("genie_space_id").strip()

# COMMAND ----------

# DBTITLE 1,Authenticate the HTTP client
WORKSPACE = WorkspaceClient()
HOST = WORKSPACE.config.host.rstrip("/")
SESSION = requests.Session()


def _call(method: str, path: str, payload: dict | None = None, timeout: float = 20) -> dict:
    """Send an authenticated Genie API request and decode the response."""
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
    attachments = message.get("attachments") or []
    answers = [(item.get("text") or {}).get("content") for item in attachments]
    queries = [(item.get("query") or {}).get("query") for item in attachments]
    answer = "\n".join(filter(None, answers)) or "(No text attachment returned.)"
    sql = "\n\n".join(filter(None, queries)) or "(No SQL attachment returned.)"
    return f"Answer:\n{answer}\n\nGenerated SQL:\n{sql}"


# COMMAND ----------

# DBTITLE 1,Ask about monthly paid revenue
UUID(SPACE_ID)
started = _call("POST", f"spaces/{SPACE_ID}/start-conversation", {"content": "What is the monthly paid revenue?"})
conversation, message = started["conversation"], started["message"]
conversation_id = conversation.get("conversation_id") or conversation["id"]
message_id = message.get("message_id") or message["id"]
path = f"spaces/{SPACE_ID}/conversations/{conversation_id}/messages/{message_id}"
print(_format_message(_poll_message(path)))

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
# MAGIC ## Deliverable
# MAGIC
# MAGIC Keep the API output. Complete `ask_genie` with the same `space_id` in both URLs.
# MAGIC In a Markdown cell, describe when an agent would call Genie versus a document retriever.
