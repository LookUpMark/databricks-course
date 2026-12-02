# Assignment 03 — Genie Agents

[Worked example](solution.py)

## Learning goals

- Configure Genie over the topic's synthetic table and express paid revenue as a testable business rule.
- Choose useful sources, descriptions, instructions and examples.
- Validate generated SQL against independently calculated answers.

## Before you start

Open the [assignment notebook](databricks_notebook_source.py), set non-empty `catalog` and `schema` widgets, and run the setup and sanity-query cells before creating the Genie Agent. They create a clearly labeled synthetic `orders` table in your personal scratch schema; the agent is created separately in the workspace UI. You need the Databricks SQL entitlement, `CAN USE` on a Pro or serverless SQL warehouse, `USE CATALOG`, `USE SCHEMA`, and `SELECT` on the data the agent queries. Creating `orders` requires `CREATE TABLE`. Replacing it also requires ownership or `MANAGE` on the table; run this only in your personal schema. When editing an existing Genie Agent, you need at least `CAN EDIT`. See [Genie Agent requirements](https://docs.databricks.com/aws/en/genie-agents/set-up).

## 1. What a Genie Agent is configured to do

A Genie Agent is a governed natural-language interface over a selected set of Unity Catalog assets. It uses the configured SQL warehouse to run queries, while Unity Catalog still evaluates data access for each end user. Sharing the agent does not give a user permission to tables they cannot read; row filters and column masks on the tables remain in force.

The quality of an answer depends on both the source data and the context supplied to the agent:

| Configuration | What it contributes | What to verify |
|---|---|---|
| Data sources | Defines which tables, views, or metric views the agent can consider. | Include only the relevant lab objects; inspect the generated SQL for the expected source. |
| Metadata | Table and column descriptions explain names and business meaning. | Comments are useful context, but are not by themselves a certified business definition. |
| Instructions | Define business rules, boundaries, and preferred behavior. | State precisely that only paid orders count as revenue. |
| SQL examples | Show the intended query shape for representative questions. | Use an ordinary read-only SELECT query, not notebook setup or write SQL. |
| Trusted assets | Allow a curated, reusable query or SQL function to guide answers when supported. | Treat this as an approved asset, not as proof that all generated SQL is correct. |

Genie has more than one answer mode. Use Chat mode for this exercise's structured question that can be answered with a single SQL query. Standard Agent mode is intended for complex, multi-step exploration; Agent mode Flash prioritizes speed for simpler questions and may be workspace-dependent. Review the SQL, result, and source for every answer regardless of mode.

This lab creates and configures a Genie Agent workspace object. It does not deploy a custom app or provide unrestricted access to the workspace.

See [Genie Agent setup](https://docs.databricks.com/aws/en/genie-agents/set-up), [Genie Agent modes](https://docs.databricks.com/aws/en/genie-agents/concepts), and [tuning Genie Agent quality](https://docs.databricks.com/aws/en/genie-agents/tune-quality/).

Further viewing: this [Genie Spaces walkthrough](https://www.youtube.com/watch?v=R6x_V4itvno) builds a space step by step, showing how example queries, join and measure definitions, and benchmarks teach the agent, and how author review of user questions and feedback feeds the next round of context.

## 2. Define the metric before asking the question

The synthetic table has one row per order. `order_id` identifies it, `order_date` determines its month, `amount` is denominated in EUR, and `status` distinguishes paid, pending and refund rows. Paid revenue sums `amount` only for `status = 'paid'`. Monthly paid revenue groups those rows by month of order date and sorts the result chronologically.

Attach the meaning of individual columns to table metadata. Put rules that apply across questions in the agent instructions and show the intended query shape under **Examples**. These sources complement one another. The example uses an ordinary read-only query, while trusted assets are curated parameterized examples or functions where supported. Inspect the generated SQL whichever evidence the agent used.

Databricks' tuning guidance treats instructions as the broadest channel: they apply to every prompt, so they should hold only context that is global and does not fit as an example query, a SQL function, or table metadata, and a rule relevant to a subset of questions belongs in one of those other formats. The agent also keeps its own knowledge store: table and column descriptions, synonyms, and hidden columns can be adjusted per agent without changing the Unity Catalog comments, and prompt matching helps map user wording — a state name, or a phrase like "paid" — to the abbreviated values actually stored in a column.

A grouped query only emits months with qualifying rows. The seed data produces January, February and April 2026. If a business user wants every month including months with zero paid revenue, that is another query contract and requires a month calendar or equivalent series and an explicit fill rule. Compare answers against the contract you chose.

## 3. Build and reuse a small reference set

Check the source, predicate, grain and calculation before judging the answer prose. Different queries can reach the same aggregate by accident. The three exercise cases use different combinations of grouping and filters.

Genie productizes this practice in a Benchmarks tab, where available in your workspace: each benchmark pairs a question with an optional ground-truth SQL answer, a run re-asks the questions and rates each response by comparing result sets, and each Genie Agent can contain up to 500 benchmark questions. A response can also be saved as a benchmark directly from the chat window. The three reference questions above are natural candidates; benchmark runs create new conversations, which matters for the cleanup in topic 04.

| Prompt | Expected result for the seed data | Query evidence |
|---|---|---|
| Total paid revenue | EUR 470 | Sum over paid rows without monthly grouping. |
| Paid revenue by month | January EUR 100, February EUR 250, April EUR 120 | Paid predicate plus order month as the grouping key. |
| Count pending orders | One | Pending predicate and an order count. |
| Revenue by country | No country dimension in the source | An explicit limitation or a clarifying question. |

Use the last case as an extension to see how Genie handles a question beyond its data. Record a weak answer and identify whether the issue is the source, the vocabulary, the query, or the presentation. Change one instruction or example, ask the original question again, and rerun a neighboring question such as the pending count. Keeping the input and reference result fixed lets you attribute observed differences more carefully.

Check access independently of quality. The warehouse executes SQL. Unity Catalog evaluates the querying identity and can apply row filters and column masks. If users have different data scope, agree on the business rule and validate an expected result for each appropriate viewer scope.

## 4. Prepare the agent for another consumer

Topic 04 calls the Genie Agent from code. Keep the agent ID in your workspace and capture the reference question that demonstrates its expected behavior. The caller should review the answer and SQL attachments if they are available. An application can surface the evidence with the answer so the same semantics check remains possible outside the UI.

To recreate this configuration in another workspace, resolve the equivalent catalog, schema, table and warehouse. Update the example's fully qualified table name and confirm that local statuses and units still match the instructions. Repeat the reference set after editing business definitions, switching the source, or changing the execution context. For a shared agent keep an accountable owner of the revenue definition and example queries.

## 5. Guided walkthrough

1. In the notebook, run the table creation cell, which also prints the comments for verification. Confirm the table and column comments describe the business meaning, especially which orders count as revenue.
2. Run the sanity SQL cell and note the reference result: paid revenue is EUR 100 for 2026-01, EUR 250 for 2026-02, and EUR 120 for 2026-04. The refund and pending rows are excluded. Compare Genie with this result.
3. In the workspace sidebar, click **Genie Agents → New**. Select the `orders` table in your lab schema and click **Create**. Genie Code opens with context suggestions; review them before accepting. To change sources later, use **Configure → Data**.
4. Under **Configure**, add two concise instructions, including the revenue definition. Under **Examples**, add a SQL example using the monthly paid-revenue query below. Replace `YOUR_CATALOG` and `YOUR_SCHEMA` with the exact values from the notebook widgets, keep the backticks, and paste only this `SELECT` query. Do not paste the notebook's `CREATE OR REPLACE TABLE` setup cell into **Examples**.

   ```sql
   SELECT date_format(order_date, 'yyyy-MM') AS month, sum(amount) AS revenue_eur
   FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.orders
   WHERE status = 'paid'
   GROUP BY date_format(order_date, 'yyyy-MM')
   ORDER BY month
   ```

   Databricks calls parameterized examples and Unity Catalog SQL functions [trusted assets](https://docs.databricks.com/aws/en/genie-agents/tune-quality/); this lab uses an ordinary example query.
5. Save the agent. Ask three natural-language questions about the sample data, for example: “What is total paid revenue?”, “Show paid revenue by month”, and “How many orders are pending?” For each response, open the generated SQL and compare it with the expected semantics and notebook result. Revenue queries should filter to `status = 'paid'`.
6. Mark one incorrect or weak answer using the available feedback control. If no answer is wrong, flag the least clear answer and explain the correction you would make.
7. Add a final Markdown cell recording a placeholder for the agent name (not its actual workspace name), the questions, SQL correctness, and an instruction you added or refined.

## Check your work

The agent uses the intended schema/table. The instructions and example query are saved, and you reviewed the SQL for all three questions.

Confirm that the monthly SQL excludes refund and pending orders and that the pending query still returns one. Record the change you made to context, the response you compared, and any access limitation.

## Deliverable

Keep notebook outputs in the workspace and record `<genie-agent>` instead of its actual name, the three questions, whether Genie generated correct SQL, and one instruction added after review.

## Cleanup

Keep the agent through topic 04 and the `orders` table through topics 05, 07 and 13. Then delete the Genie Agent from its **⋮** menu if you no longer need it and uncomment the notebook cleanup cell to drop the assignment's `orders` table. Keep your schema. Deleting the agent/table requires appropriate ownership or privileges.
