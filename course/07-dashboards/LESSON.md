# Assignment 07 — AI/BI Dashboards

## Before you start
Complete [topic 03](../03-genie/LESSON.md) and keep its `orders` table. Use the same catalog and existing personal schema in the notebook widgets. You need `USE CATALOG`, `USE SCHEMA`, `CREATE TABLE` on that schema to create the view, and `SELECT` on `orders`. You also need the Databricks SQL entitlement, `CAN USE` on a SQL warehouse, and permission to create and publish a dashboard.

In the [notebook](databricks_notebook_source.py), run the setup and **Exercise 1 — curated view** cells with your catalog and schema. This creates `<catalog>.<schema>.v_orders_revenue`. Then run the verification queries in the next cell to check that the view returns data. Do this preparation once before creating the dashboard; the `CREATE VIEW` statement is not a dashboard dataset query.

## From curated data to a published view

A dashboard separates data preparation from presentation. The notebook creates one governed view that defines the revenue rule; each dashboard dataset is a read query over that view; visualizations map returned fields to charts and KPI widgets. Keeping the business rule in the view prevents separate dashboard queries from silently defining revenue differently.

| Dashboard element | Role in this lab |
|---|---|
| Curated view | Converts non-paid amounts to zero so all datasets share one revenue definition. |
| SQL dataset | Supplies a result set to one or more visualizations. It should be a read-only SELECT for this exercise. |
| Visualization | A line chart shows a date trend, a bar chart compares categories, and a counter shows one aggregate. |
| Filter | Narrows what a visualization displays. A filter is a presentation control, not a security boundary. |
| Published dashboard | A snapshot that viewers can access. Later edits to the draft are not reflected until it is published again. |

### Choose the data identity before sharing

With **Share data permissions**, queries use the publisher's data permissions. Viewers may see results even without direct access to the underlying tables; this can expose data. With **Individual data permissions**, each viewer's Unity Catalog permissions determine the data returned, including applicable row filters and column masks. Compute access still uses the publisher's credentials. Choose the mode based on the audience and verify the intended access before publishing.

Dashboard filters only affect display and can be changed by viewers. Enforce row and column access through Unity Catalog, not through a hidden chart or fixed filter. See [dashboard sharing](https://docs.databricks.com/aws/en/dashboards/share/share) and [dashboard filters](https://docs.databricks.com/aws/en/dashboards/manage/filters/).

## Walkthrough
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

## Deliverable
Record `<dashboard-url>`, the intended audience category, and one paragraph proposing an operations-health widget and why it helps. Do not copy user or group names into saved notes.

## Worked solution
See [solution.py](solution.py) for a complete example with an example deliverable. Keep its redacted URL shape in saved notes.

## Cleanup

Delete or unpublish the dashboard you created. Drop the revenue view only if you own it and no one needs it. Keep the topic 03 `orders` table through topic 13.
