# Assignment 13 — Genie Ontology

Worked example: [solution notebook](solution.py).

## Before you start
Read the official [Genie overview](https://docs.databricks.com/aws/en/genie/), [Genie One](https://docs.databricks.com/aws/en/genie-one), and [Genie Code](https://docs.databricks.com/aws/en/genie-code) documentation. Open the [assignment notebook](databricks_notebook_source.py), set its `catalog` and `schema` widgets to your personal schema from Assignment 02, and run the inventory and comment-verification cells. The notebook reads the synthetic `orders` table from topic 03 and does not establish production quality or certification.

## How the ontology contributes context

Genie Ontology combines governed definitions you model with patterns it learns from Databricks assets and usage. Genie One and Genie Code search the same ontology, but a response can surface different context depending on the product surface, feature, permissions, and workspace configuration.

| Knowledge source | What it contains | How to improve it |
|---|---|---|
| Modeled knowledge | Explicit business definitions and governed semantics. | Define important measures in metric views; group assets in domains/subdomains; document terms in Pages; certify trusted assets and deprecate obsolete ones. |
| Learned knowledge | Snippets inferred from existing dashboards, queries, Genie Agents, and other eligible assets and usage. | Update or govern the source asset; snippets are generated and are not edited directly. |

Metric views define measures once and allow users and agents to group them by available dimensions. Domains organize data assets by business area. Pages define a business term, its meaning, synonyms, and related assets. Certification signals that the organization vouches for an asset; it is a governance action, not a label to apply to an unreviewed scratch table.

When sources conflict, modeled knowledge and certified or curated assets generally have more authority than learned snippets. Learned signals can include recency and usage; they are useful hints, not an authoritative substitute for a business definition. Inspect the sources or citations the product actually shows before attributing its answer to a particular asset.

Genie Search context is available to Genie One but is not used by Genie Code. An external agent can use the Genie One MCP where available, under Unity Catalog permissions. A table comment may help describe a table, but this inspection lab does not create a Page, metric view, domain, or certification.

See [Genie Ontology](https://docs.databricks.com/aws/en/genie/genie-ontology/), [metric views](https://docs.databricks.com/aws/en/uc-semantics/metric-views/), [domains](https://docs.databricks.com/aws/en/uc-semantics/domains), [Pages](https://docs.databricks.com/aws/en/uc-semantics/pages), and [certified or deprecated data](https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data).

## Walkthrough
1. In Catalog Explorer, open the catalog and personal schema from the notebook widgets, select `orders`, and inspect its description and column comments. Confirm that the table and comments identify the data as synthetic and define paid orders as revenue.
2. Observe any certification label/status; do not certify this synthetic scratch table. Record if a control is unavailable.
3. Open Genie One from workspace navigation. If `orders` is discoverable to your identity, ask “What was the monthly paid revenue in EUR?” Compare the answer with the topic 03 sanity query: EUR 100 for January, EUR 250 for February, and EUR 120 for April 2026. Review any generated SQL/citations the UI displays; if SQL is shown, check that it filters to `status = 'paid'`. Record unavailable features rather than assuming the table comment was used.
4. In a separate notebook or SQL editor, open Genie Code and ask it to explain the `orders` definition or draft a query for monthly paid revenue. Review generated code before running it. Genie Code is a coding/data assistant; Genie One is the simplified data interaction interface. Summarize what each product showed using only the course's synthetic data and without workspace-specific names or IDs.
5. Compare only what you directly observed. Genie One and Genie Code search the same Genie Ontology: modeled knowledge is governed context you define through Unity Catalog semantics (for example metric views, domains, Pages, certification); learned knowledge is snippets extracted from assets and usage. What context is surfaced or usable can still vary by product surface, feature, permissions, and workspace configuration. Summarize discrepancies without copying workspace-specific names, IDs, or data; otherwise mark your conflict as hypothetical. Do not assume a table comment alone is modeled ontology context.
6. Do not certify the synthetic scratch table. Explain that its generated sample rows are not quality-reviewed, authoritative business data.

## Check your work
The notebook inventory is complete. Your notes distinguish inspected Genie One output from Genie Code assistance, and document unavailable UI features without treating their absence as a failure.

## Deliverable
Record a summary of the Genie One answer/SQL review, the separate Genie Code observation, a real or clearly hypothetical discrepancy, and why synthetic scratch data must not be certified. Use only the course's synthetic data; omit workspace-specific names, IDs, and non-synthetic output.

## Cleanup

This is an inspection exercise and creates no new objects. Keep `orders` until all dependent labs are complete; use topic 03's cleanup instructions when it is safe to remove.
