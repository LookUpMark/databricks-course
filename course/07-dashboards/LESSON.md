# Assignment 07 — AI/BI Dashboards

[Worked example](solution.py)

## Learning goals

- Define paid revenue once and build three dashboard datasets at explicit grains.
- Choose visualization fields, labels and data permissions deliberately.
- Verify the published experience and explain what changes in operational deployment.

## Before you start

Complete [topic 03](../03-genie/LESSON.md) and keep its `orders` table. Use the same catalog and existing personal schema in the notebook widgets. You need `USE CATALOG`, `USE SCHEMA`, `CREATE TABLE` on that schema to create the view, and `SELECT` on `orders`. You also need the Databricks SQL entitlement, `CAN USE` on a SQL warehouse, and permission to create and publish a dashboard.

In the [notebook](databricks_notebook_source.py), run the setup and **Exercise 1 — curated view with revenue semantics** cells with your catalog and schema. This creates `<catalog>.<schema>.v_orders_revenue`. Then run the verification queries in the next cell to check that the view returns data. Do this preparation once before creating the dashboard; the `CREATE VIEW` statement is not a dashboard dataset query.

## 1. From curated data to a published view

A dashboard separates data preparation from presentation. The notebook creates one governed view that defines the revenue rule; each dashboard dataset is a read query over that view; visualizations map returned fields to charts and KPI widgets. Keeping the business rule in the view prevents separate dashboard queries from silently defining revenue differently.

| Dashboard element | Role in this lab |
|---|---|
| Curated view | Converts non-paid amounts to zero so all datasets share one revenue definition. |
| SQL dataset | Supplies a result set to one or more visualizations. It should be a read-only SELECT for this exercise. |
| Visualization | A line chart shows a date trend, a bar chart compares categories, and a counter shows one aggregate. |
| Filter | Narrows what a visualization displays. A filter is a presentation control, not a security boundary. |
| Published dashboard | A snapshot that viewers can access. Later edits to the draft are not reflected until it is published again. |

The canvas itself is paginated. A dashboard can hold several named pages, so an overview can sit beside detail views instead of every widget stacking on one canvas. Pages are added from the page tab bar on the canvas, and a page can be hidden from the published version while work on it continues. See [author dashboards](https://docs.databricks.com/aws/en/dashboards/manage).

### Choose the data identity before sharing

With **Share data permissions**, queries use the publisher's data permissions. Viewers may see results even without direct access to the underlying tables; this can expose data. With **Individual data permissions**, each viewer's Unity Catalog permissions determine the data returned, including applicable row filters and column masks. Compute access still uses the publisher's credentials. Choose the mode based on the audience and verify the intended access before publishing.

Dashboard filters only affect display and can be changed by viewers. Enforce row and column access through Unity Catalog, not through a hidden chart or fixed filter. See [dashboard sharing](https://docs.databricks.com/aws/en/dashboards/share/share) and [dashboard filters](https://docs.databricks.com/aws/en/dashboards/manage/filters/).

Filters also differ in scope. A global filter applies across all pages for visualizations that share a dataset; a page-level filter applies to every visualization on one page; a widget-level filter is a static value the author sets on a single widget, which viewers cannot change. Because scope interacts with dataset wiring, recheck totals after moving a filter to a different scope.

Where enabled, a published dashboard can include a companion Genie Agent that lets viewers explore the dashboard data conversationally beyond the fixed widgets. It reads the same dashboard datasets, so treat enabling it as part of the publishing review, not as a separate data grant. See [Genie for dashboard insights](https://docs.databricks.com/aws/en/dashboards/genie-spaces).

Further viewing: the official [AI/BI Dashboard build walkthrough](https://www.youtube.com/watch?v=mEmnp1B6PUU) builds a multi-page dashboard with assistant-assisted widgets, global filters, and a published share in a few minutes.

## 2. Define dataset grains and check that totals agree

The source and revenue view have one row per order. The view assigns the order amount to paid rows and zero to other statuses. Each dataset chooses its own aggregation over that shared rule. This makes the status chart include pending and refund categories with zero counted revenue and keeps the KPI consistent with the sum of daily values.

| Dataset | Result grain | Expected shape |
|---|---|---|
| Daily revenue | One row per date represented in the source | Five dates. March 1 and May 11 contribute zero. Dates absent from the source remain absent. |
| Revenue by status | One row per status | Paid EUR 470, pending zero, refund zero. |
| Total revenue KPI | One row for the full input | EUR 470 before applying any dashboard filters. |

Place the time field on the horizontal axis and revenue on the vertical axis of the line chart. Use status categories and their aggregate for the bar chart. Set the counter to `total_revenue`, with EUR in its label or formatting. Titles should distinguish a sum from an order count. Recheck all totals after adding a filter. A date control can only affect the widgets it is wired to, and dataset grain determines which fields are available to wire up.

An operational widget needs its own question and data contract. For example, a count of pending orders by order date shows backlog activity in this synthetic dataset. Define pending counts explicitly and include a time window or last refreshed timestamp if readers must decide whether to act. A revenue chart alone cannot show order processing health.

## 3. Separate the viewer experience from the query identity

When reviewing publication, answer three questions. Who can open the published dashboard? Which credentials are used for data? Which compute runs the datasets? The answer to the first is the dashboard sharing configuration. The data permission mode determines whether the publisher's or the individual viewer's access applies. The selected warehouse supplies the compute.

Before publishing with publisher data permissions, review exactly which result sets would be available to the intended audience. With individual data permissions, confirm that a viewer who has the expected catalog access can render the dashboards and that a viewer with a narrower scope receives only their authorized results or the expected permission outcome. A visualization can hide a field from view, but that is a design choice. Enforce access on the governed objects.

When a chart is blank, use the dataset editor to see whether the query returns rows. Check the configured warehouse, resolved view name, viewer data identity, filters and chart bindings in that order. Record if the saved draft runs but the published URL still has the preceding configuration. Republish after updating the draft.

## 4. Take a dashboard from a lab to a release

Keep a record of the governed view definition, read queries, warehouse, audience and data permission mode. Confirm each dataset against the signed-off metric definition before publishing. A development dashboard can be moved through an exported definition or a bundle when the team needs reviewable deployment. Resolve environment-specific data and warehouse dependencies before publication.

For production, decide whether data freshness comes from queries, scheduled refreshes or upstream jobs. Give viewers a freshness signal when decisions depend on recent data. Before replacing a published version, capture its existing configuration and check the new version against the same seed or validation cases. An owner should be able to explain how to restore a previously published configuration if a required chart or permission setting changes.

## 5. Guided walkthrough

1. In the sidebar, select **New → Dashboard**. Name it for the assignment.
2. Under **Data**, select **Add SQL dataset** and create three separate datasets. Before running each query, replace `YOUR_CATALOG` and `YOUR_SCHEMA` with the exact catalog and schema you entered in the notebook widgets. Keep the backticks around the identifiers, but do not paste the placeholder names literally. The notebook's `CREATE VIEW` statement is already run in the preparation step above; add only these `SELECT` queries as datasets:

   **Daily revenue**

   ```sql
   SELECT order_date, SUM(revenue) AS daily_revenue
   FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
   GROUP BY order_date
   ORDER BY order_date
   ```

   **Revenue by status**

   ```sql
   SELECT status, SUM(revenue) AS total
   FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
   GROUP BY status
   ORDER BY total DESC
   ```

   **Total revenue KPI**

   ```sql
   SELECT SUM(revenue) AS total_revenue
   FROM `YOUR_CATALOG`.`YOUR_SCHEMA`.v_orders_revenue
   ```

   Run each query in the dataset editor and confirm it returns rows. If you paste `YOUR_CATALOG` or `YOUR_SCHEMA` unchanged, the query will fail: use the real widget values instead.
3. Add a line chart bound to **Daily revenue**, a bar chart bound to **Revenue by status**, and a counter bound to **Total revenue KPI**. Use the date/status and measure fields returned by those queries.
4. Arrange and title the widgets so the dashboard can be read without opening the queries. Save the dashboard.
5. Select **Publish** and choose a [data permission mode](https://docs.databricks.com/aws/en/dashboards/share/share).
   - **Share data permissions** uses the publisher's data and compute permissions. Use it only if you intend to share those results with the selected audience.
   - **Individual data permissions** evaluates data access using each viewer's own permissions. The warehouse uses the publisher's credentials. Grant viewers access to the dashboard and the Unity Catalog objects it queries.
6. Copy the published URL to open the dashboard and share it with the intended users or group.
7. In the notebook deliverable, use `<dashboard-url>` instead of the actual URL. Explain one additional widget useful for operations health without listing user or group names.

## Check your work

The dashboard is published, all three widgets render data from the curated view, and its intended audience is set. Keep the actual URL and access list in the workspace.

Confirm the published KPI equals the sum of the daily and status datasets for the unfiltered seed data. Explain the dashboard audience and data permission mode, and how you would verify the view using a viewer with the intended scope.

## Deliverable

Record `<dashboard-url>`, the intended audience category, and one paragraph proposing an operations-health widget and why it helps. Do not copy user or group names into saved notes.

## Cleanup

Delete or unpublish the dashboard you created. Drop the revenue view only if you own it and no one needs it. Keep the topic 03 `orders` table through topic 13.
