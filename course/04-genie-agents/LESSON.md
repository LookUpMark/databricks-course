# Assignment 04 — Genie as an Agent Tool

[Worked example](solution.py)

## Learning goals

- Trace a Genie request across start, polling and attachment parsing.
- Generalize the example into a bounded question tool.
- Design the handoff between a structured analytics tool and document retrieval.

## Before you start

Complete Assignment 03 and have the Genie Agent ID available. Open the [assignment notebook](databricks_notebook_source.py) and enter that ID in the `genie_space_id` widget. The widget and Chat mode API still call this a `space_id`: the compatible conversation endpoint is `/api/2.0/genie/spaces/{space_id}/...`, even though the current UI product is named Genie Agents. Use Databricks notebook authentication through `WorkspaceClient` and a supported `requests` client; never paste a personal access token into notebook source or output. The caller needs at least `CAN VIEW` on the Genie Agent and `SELECT` on its Unity Catalog data. The example uses synthetic data from topic 03.

The separate [Agent mode API](https://docs.databricks.com/api/genie/v1/agent-mode-create-response) streams responses through `/api/2.0/genie/agents/{agent_id}/responses`. The exercise demonstrates Chat mode with polling.

## 1. The request lifecycle and the agent-tool pattern

This notebook uses the Genie Chat mode conversation API. The API path retains the legacy term spaces and a space_id, even though the current workspace object is called a Genie Agent. Keep the actual ID in the widget only.

A Chat mode request is asynchronous:

1. Send a start-conversation request with a question. The response contains a conversation ID and a message ID.
2. Poll that message endpoint until the message is in a terminal state.
3. On COMPLETED, inspect the attachments for the answer, generated SQL, query result, or visualization. Not every response contains every attachment.
4. Treat FAILED, CANCELLED, and a local timeout as distinct outcomes. A timeout means the client stopped waiting; it does not prove that the server-side query was cancelled.

The notebook authenticates with the Databricks SDK and reuses its workspace host and authentication headers. Do not put a personal token in the request code. The caller needs CAN VIEW on the Genie Agent and SELECT on the data; Unity Catalog evaluates access as that caller. The demo limits polling to 90 seconds. Production clients need bounded polling, transient-error handling, and backoff appropriate to the supported API limits.

The docs turn those practices into concrete numbers: poll the message status every 1 to 5 seconds until a terminal status such as COMPLETED, FAILED, or CANCELLED arrives, and limit polling to 10 minutes for most queries, returning a timeout or a prompt to check manually if there is no conclusive response. The API does not retry failed requests, so a client adds its own queuing and exponential backoff.

Chat mode is intended for a structured question answered by SQL. The separate Agent mode API streams a more complex investigation and can use attached MCP tools. This lab deliberately calls Chat mode so you can inspect the generated SQL and wire a single predictable tool into a custom agent.

This handoff is the API's purpose: Databricks documents the conversation API as the way to bring Genie answers into chat platforms such as Slack or Teams, or into custom interfaces and agent frameworks, rather than only in the workspace. Databricks also maintains a LangChain integration whose `GenieAgent` class wraps a space ID as a ready-made tool; the manual start, poll, and format loop in this notebook shows what such a wrapper does on your behalf. See the [LangChain GenieAgent reference](https://api-docs.databricks.com/python/databricks-ai-bridge/latest/databricks_langchain.html).

In a larger agent, route by task rather than asking one tool to answer everything: send structured questions to Genie, unstructured document questions to an approved RAG retriever, then combine the evidence and identify which source supports each claim. Keep Genie output and SQL available for review; do not execute generated SQL or perform writes automatically.

See the [Genie conversation API](https://docs.databricks.com/aws/en/genie-agents/conversation-api), [Agent mode API](https://docs.databricks.com/api/genie/v1/agent-mode-create-response), and [Genie Agent ACLs](https://docs.databricks.com/aws/en/security/auth/access-control).

Further viewing: an official Databricks [session on turning Genie into an agent](https://www.youtube.com/watch?v=So9GyWTSyAc) shows the conversation APIs embedding an agent in chat platforms and agent frameworks, and a community [use-case discussion](https://www.youtube.com/watch?v=cXSKzbijy3M) walks a Genie-API chat bot built on the same endpoints over security-log data.

## 2. Follow the identifiers across the lifecycle

A conversation groups turns. A message belongs to a conversation and is the unit the client waits for. The first `POST` starts a conversation and returns both identifiers. The subsequent `GET` path uses the same agent ID alongside the returned conversation and message IDs. Poll the message created for this question so the result cannot be confused with a previous turn.

| Value | Where it comes from | How it is used |
|---|---|---|
| Agent ID | The topic 03 Genie Agent | Selects the Chat mode API resource. The code validates its UUID. |
| Conversation ID | Start response | Locates the new conversation under that agent. |
| Message ID | Start response | Locates the question's current status and response. |
| Attachments | Completed message | Supplies answer text and SQL when available. |

The SDK supplies workspace authentication. The HTTP session handles transport. Keep the resource and question separate from the caller credentials. A valid UUID can still refer to an agent in a different workspace. Check the workspace selected by the SDK if the API call fails. Starting a conversation demonstrates that the API received the question. Inspect the terminal message to see whether it produced evidence.

## 3. Make the tool result explicit about evidence

The example uses a bounded polling window of up to 90 seconds and a default per-request timeout of 20 seconds. The helper treats `FAILED`, `CANCELLED`, and `QUERY_RESULT_EXPIRED` as terminal errors. The local timeout says the client stopped waiting. For a production wrapper, keep a completion status and enough diagnostic context to investigate through authorized logs. Use placeholders in shared exercise notes.

Be deliberate about retrying calls. If the response to the start request is lost after the server creates the conversation, sending the start again can create a duplicate. Polling a previously returned message is a different operation. A retry of that read can target the same message within a bounded wait.

The formatting helper extracts text and SQL when present. If an attachment is missing, keep that fact visible in the tool response. Assess the generated SQL using topic 03's definition of monthly paid revenue. The SQL is useful evidence to review. The wrapper formats it and leaves any further query decisions to its caller.

## 4. Route by evidence and user task

Consider “What was paid revenue in February, and what is the refund policy?” The revenue question belongs to Genie and resolves to EUR 250 for the seed data. The policy question belongs to an approved document retriever and should carry the passage and its source when available. In a combined answer, identify which tool supports each claim. If one tool fails, report the portion supported by the other and indicate which evidence is missing.

Give the wrapper a stable interface before registering it with a model. Configure an allowed Genie Agent ID, validate a nonempty question, and represent timeouts and missing evidence explicitly. Keep the model's routing decision separate from the calling identity and the Unity Catalog permissions behind it. This makes caller access and tool behavior independently reviewable.

Test a structured-only prompt, a document-only prompt, and the mixed example. For each, outline what each tool should receive and which evidence it should return. Topic 05 adds tracing that can be used to observe the same decisions during execution.

## 5. Guided walkthrough

1. Copy the raw agent ID (UUID) from its workspace URL or settings page and enter only that ID in the `genie_space_id` notebook widget. The API path `/spaces/{space_id}/...` is documentation notation: the braces are not part of the ID or a value to paste. The endpoint retains the legacy “space” name for compatibility.
2. Run the first API cell to send its sample question, “What is the monthly paid revenue?” It polls until `COMPLETED` or another terminal status, then prints the answer and generated SQL. Compare monthly paid amounts with topic 03 (EUR 100 in January, EUR 250 in February, and EUR 120 in April 2026). A terminal `FAILED` status or poll timeout is an error; inspect the sanitized error and retry only after addressing it.
3. If the request fails, confirm the agent ID, workspace host, and that your identity can use the agent. If SDK notebook authentication is unavailable on your compute, use workspace-approved compute or record the limitation and review the code and reference answer in `solution.py`. Do not expose credentials when troubleshooting. See the [Get conversation message API](https://docs.databricks.com/api/genie/v1/genie-get-conversation-message).
4. In the `ask_genie` cell, replace `raise NotImplementedError` with the request/poll/format flow from the preceding cell. Validate the ID with `UUID`, trim the question and ID, use that same ID in the start-conversation and message URLs, poll the returned message until completion, and return readable answer and SQL attachments. Test it with `ask_genie("What is the monthly paid revenue?")`, then compare with the [worked solution](solution.py).
5. In a Markdown cell, sketch an agent that routes analytical questions to Genie and document questions to a RAG retriever. State how the agent would decide which tool to call and how it would show the generated SQL for verification.

## Check your work

A successful question produces a completed Genie response; the completed tool stub accepts a question and returns its answer.

Confirm that `ask_genie` accepts a question and uses the same validated agent ID for both calls. Show the paid-revenue filter in a successful response or record the first permission, authentication, or availability issue you observed.

## Deliverable

Keep the successful API output, complete `ask_genie`, and document how Genie and RAG would divide question types in one agent.

## Cleanup

The request adds a conversation to your Genie Agent. Delete the conversation from the Genie interface if you no longer need it. Remove the agent only if you own it and no longer need it.
