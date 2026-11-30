# Assignment 03 — Genie Agents

## Before you start
Open the [assignment notebook](databricks_notebook_source.py), set non-empty `catalog` and `schema` widgets, and run the setup and sanity-query cells before creating the Genie Agent. They create a clearly labeled synthetic `orders` table in your personal scratch schema; the agent is created separately in the workspace UI. You need the Databricks SQL entitlement, `CAN USE` on a Pro or serverless SQL warehouse, `USE CATALOG`, `USE SCHEMA`, and `SELECT` on the data the agent queries. Creating `orders` requires `CREATE TABLE`. Replacing it also requires ownership or `MANAGE` on the table; run this only in your personal schema. When editing an existing Genie Agent, you need at least `CAN EDIT`. See [Genie Agent requirements](https://docs.databricks.com/aws/en/genie-agents/set-up).

## What a Genie Agent is configured to do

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

## Walkthrough
1. In the notebook, run the table creation cell and the comment-verification cell. Confirm the table and column comments describe the business meaning, especially which orders count as revenue.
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
The agent uses the intended schema/table, instructions and the example query are saved, and you reviewed the SQL for all three questions.

## Deliverable
Keep notebook outputs in the workspace and record `<genie-agent>` instead of its actual name, the three questions, whether Genie generated correct SQL, and one instruction added after review.

## Cleanup
Keep the agent through topic 04 and the `orders` table through topics 05, 07 and 13. Then delete the Genie Agent from its **⋮** menu if you no longer need it and uncomment the notebook cleanup cell to drop the assignment's `orders` table. Keep your schema. Deleting the agent/table requires appropriate ownership or privileges.

## Worked solution

Compare your work with the [solution notebook](solution.py).
