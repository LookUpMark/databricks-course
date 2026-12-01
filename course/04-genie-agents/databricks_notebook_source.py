# Databricks notebook source

# MAGIC %md
# MAGIC # Assignment 04 — Genie as an agent tool
# MAGIC
# MAGIC Use the Genie Agent from topic 03. The Chat mode API retains its `/spaces/{space_id}` path, so set the agent ID in the `genie_space_id` widget.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Trace a Genie request across start, polling and attachment parsing.
# MAGIC - Generalize the example into a bounded question tool.
# MAGIC - Design the handoff between a structured analytics tool and document retrieval.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Keep the topic 03 Genie Agent and reference SQL available. Use a notebook environment with `WorkspaceClient` authentication and access to the agent and its data. Set `genie_space_id` to the topic 03 agent's raw UUID.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Follow the identifiers across the lifecycle
# MAGIC
# MAGIC A conversation groups turns. A message belongs to a conversation and is the unit the client waits for. The first `POST` starts a conversation and returns both identifiers. The subsequent `GET` path uses the same agent ID alongside the returned conversation and message IDs. Poll the message created for this question so the result cannot be confused with a previous turn.
# MAGIC
# MAGIC | Value | Where it comes from | How it is used |
# MAGIC |---|---|---|
# MAGIC | Agent ID | The topic 03 Genie Agent | Selects the Chat mode API resource. The code validates its UUID. |
# MAGIC | Conversation ID | Start response | Locates the new conversation under that agent. |
# MAGIC | Message ID | Start response | Locates the question's current status and response. |
# MAGIC | Attachments | Completed message | Supplies answer text and SQL when available. |
# MAGIC
# MAGIC The SDK supplies workspace authentication. The HTTP session handles transport. Keep the resource and question separate from the caller credentials. A valid UUID can still refer to an agent in a different workspace. Check the workspace selected by the SDK if the API call fails. Starting a conversation demonstrates that the API received the question. Inspect the terminal message to see whether it produced evidence.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Make the tool result explicit about evidence
# MAGIC
# MAGIC The example uses a bounded polling window of up to 90 seconds and a default per-request timeout of 20 seconds. The helper treats `FAILED`, `CANCELLED`, and `QUERY_RESULT_EXPIRED` as terminal errors. The local timeout says the client stopped waiting. For a production wrapper, keep a completion status and enough diagnostic context to investigate through authorized logs. Use placeholders in shared exercise notes.
# MAGIC
# MAGIC Be deliberate about retrying calls. If the response to the start request is lost after the server creates the conversation, sending the start again can create a duplicate. Polling a previously returned message is a different operation. A retry of that read can target the same message within a bounded wait.
# MAGIC
# MAGIC The formatting helper extracts text and SQL when present. If an attachment is missing, keep that fact visible in the tool response. Assess the generated SQL using topic 03's definition of monthly paid revenue. The SQL is useful evidence to review. The wrapper formats it and leaves any further query decisions to its caller.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Route by evidence and user task
# MAGIC
# MAGIC Consider “What was paid revenue in February, and what is the refund policy?” The revenue question belongs to Genie and resolves to EUR 250 for the seed data. The policy question belongs to an approved document retriever and should carry the passage and its source when available. In a combined answer, identify which tool supports each claim. If one tool fails, report the portion supported by the other and indicate which evidence is missing.
# MAGIC
# MAGIC Give the wrapper a stable interface before registering it with a model. Configure an allowed Genie Agent ID, validate a nonempty question, and represent timeouts and missing evidence explicitly. Keep the model's routing decision separate from the calling identity and the Unity Catalog permissions behind it. This makes caller access and tool behavior independently reviewable.
# MAGIC
# MAGIC Test a structured-only prompt, a document-only prompt, and the mixed example. For each, outline what each tool should receive and which evidence it should return. Topic 05 adds tracing that can be used to observe the same decisions during execution.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Set the UUID in `genie_space_id` and run the SDK authentication cell.
# MAGIC 2. Run **Ask about monthly paid revenue** and trace the new IDs from the start response to the message path. Inspect the returned answer and SQL, then compare with topic 03.
# MAGIC 3. Implement `ask_genie` by generalizing the demonstration. Trim and validate the inputs, start the conversation, wait for the returned message and format completed attachments.
# MAGIC 4. Call the function with the sample question. Describe how it behaves on timeout or a missing SQL attachment.
# MAGIC 5. Sketch the two-tool routing policy and explain the evidence it should show for the mixed example.

# COMMAND ----------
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
# MAGIC ## Check your work
# MAGIC
# MAGIC Confirm that `ask_genie` accepts a question and uses the same validated agent ID for both calls. Show the paid-revenue filter in a successful response or record the first permission, authentication, or availability issue you observed.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Keep the API output. Complete `ask_genie` with the same `space_id` in both URLs.
# MAGIC In a Markdown cell, describe when an agent would call Genie versus a document retriever.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the topic 03 source as required by later assignments. Remove your own practice conversation in the Genie UI if you no longer need its evidence.
