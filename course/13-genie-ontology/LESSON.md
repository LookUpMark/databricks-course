# Assignment 13 — Genie Ontology

Worked example: [solution notebook](solution.py).

## Learning goals

- Explain which kinds of governed and learned knowledge contribute to Genie context.
- Compare what Genie One and Genie Code can actually show for the same synthetic definition.
- Design an owned metric definition and a verification process for its consumers.

## Before you start

Read the official [Genie overview](https://docs.databricks.com/aws/en/genie/), [Genie One](https://docs.databricks.com/aws/en/genie-one), and [Genie Code](https://docs.databricks.com/aws/en/genie-code) documentation. Open the [assignment notebook](databricks_notebook_source.py), set its `catalog` and `schema` widgets to your personal schema from Assignment 02, and run the inventory and comment-verification cells. The notebook reads the synthetic `orders` table from topic 03 and does not establish production quality or certification.

## 1. How the ontology contributes context

Genie Ontology combines governed definitions you model with patterns it learns from Databricks assets and usage. Genie One and Genie Code search the same ontology, but a response can surface different context depending on the product surface, feature, permissions, and workspace configuration.

| Knowledge source | What it contains | How to improve it |
|---|---|---|
| Modeled knowledge | Explicit business definitions and governed semantics. | Define important measures in metric views; group assets in domains/subdomains; document terms in Pages; certify trusted assets and deprecate obsolete ones. |
| Learned knowledge | Snippets inferred from existing dashboards, queries, Genie Agents, and other eligible assets and usage. | Update or govern the source asset; snippets are generated and are not edited directly. |

Metric views define measures once and allow users and agents to group them by available dimensions. Domains organize data assets by business area. Pages define a business term, its meaning, synonyms, and related assets. Certification signals that the organization vouches for an asset; it is a governance action, not a label to apply to an unreviewed scratch table.

An asset can belong to more than one domain at once. Domains narrow the space an agent searches when a question names a business area, which is why placing the relevant objects together helps discovery.

When sources conflict, modeled knowledge and certified or curated assets generally have more authority than learned snippets. Learned signals can include recency and usage; they are useful hints, not an authoritative substitute for a business definition. Inspect the sources or citations the product actually shows before attributing its answer to a particular asset.

Genie ranks both kinds of context with OntoRank, the authority-aware algorithm of Genie Ontology: it weighs signals such as certification, usage, authorship, and freshness when it selects among competing sources, and it is the mechanism behind the authority order above. See the [Genie Ontology announcement](https://www.databricks.com/blog/announcing-ga-genie-ontology).

Genie Search context is available to Genie One but is not used by Genie Code. An external agent can use the Genie One MCP where available, under Unity Catalog permissions. A table comment may help describe a table, but this inspection lab does not create a Page, metric view, domain, or certification.

Genie Search also feeds the ontology: material retrieved from connected sources such as tickets and wikis becomes evidence the ranking can weigh, under each source's own permissions, so a question surfaces only what the asking user could already access. Separately from this organizational context, Genie One can hold personal context: preferences and definitions a user saves in personal memory steer only that user's experience.

See [Genie Ontology](https://docs.databricks.com/aws/en/genie/genie-ontology/), [metric views](https://docs.databricks.com/aws/en/uc-semantics/metric-views/), [domains](https://docs.databricks.com/aws/en/uc-semantics/domains), [Pages](https://docs.databricks.com/aws/en/uc-semantics/pages), and [certified or deprecated data](https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data).

Further viewing: [a Databricks product deep dive on Genie Ontology](https://www.youtube.com/watch?v=HtR5m5VjaDQ) shows the thinking trace, citations, and learned snippets on a demo workspace.

## 2. Give each kind of knowledge a job

Consider “monthly paid revenue in EUR.” The table comment can tell analysts what `amount` and `status` mean. A metric view could define the paid revenue calculation and a compatible order month dimension. A Page could define the term and link to that governed measure. A domain can place the relevant objects with other data owned by the same part of the organization. These artifacts solve different parts of the discovery and reuse problem.

Learned context can reflect how existing queries and dashboards access a dataset. It can help the system locate familiar usage, but an older dashboard may show a prior definition. Consider an example where a report once summed all order amounts and a later agreed measure filters to paid orders. Document the approved semantics, update or retire the outdated asset through its owner, and review the observed answer again. A learned snippet is generated from its source and has no independent editing workflow.

Certification signals governance review of a particular asset. Set criteria for ownership, source quality, checks and maintenance before using it. In this inspection exercise the rows are deliberately synthetic, so their comments illustrate intent without representing an approved business asset. Leave the scratch data uncertified. [Genie Ontology](https://docs.databricks.com/aws/en/genie/genie-ontology/)

## 3. Compare product surfaces with the same reference

Use the same namespace and reporting question in both surfaces where possible. Record whether the surface could resolve the table, whether it showed supporting context, and whether it emitted valid read SQL. Genie One can answer a data question and expose evidence depending on its mode and configuration. Genie Code can draft or explain a query in a notebook or SQL editor. Review code before execution and keep each product's observed behavior separate.

Genie One is aimed at business users, and Genie Code at developers and technical practitioners.

| Review question | Evidence to record |
|---|---|
| Was the table discoverable? | Which authorized source the surface identified, or that none was visible. |
| Was paid revenue calculated correctly? | The `status = 'paid'` predicate and the expected reference amounts when SQL or results were shown. |
| Was the source of the definition visible? | Actual SQL, citation, or displayed context. Attribute only what you can observe. |
| Did the two surfaces differ? | The difference in output, permissions, configured context or feature availability. |

If a surface returns all orders as revenue, inspect the queries and rerun with the precise phrase “paid revenue.” Compare against January EUR 100, February EUR 250 and April EUR 120 in 2026. If the answer changes, record the prompt and query differences. Without displayed sources, describe an apparent conflict as an observation or hypothesis. Matching the seed result is evidence about the answer and doesn't identify which internal context was used.

## 4. Plan how to publish a maintained definition

For a governed release of a real measure, first identify the definition owner and the authoritative source. Write the intended measure, reporting grain, date field, units, exclusions and assumptions. For paid revenue, include how refunds are represented, whether they ever reduce the total, and how the business wants months with no paid rows displayed. Select a metric view for reusable semantics and a Page for human-readable explanation where appropriate.

Review the required access for readers before publishing. Offer a small set of approved questions spanning a total, a grouping, and a field absent from the source. Compare Genie behavior after changes to the governed definition or downstream reports. Run the review with the intended identity so a data access issue is distinguishable from a semantics issue. If older assets still express a conflicting definition, identify the impacted consumers and plan how to replace or deprecate those assets.

The assignment deliverable is the inspection and this release plan. Topic 03 configured a single Genie Agent with selected data. This topic examines how governed context can be shared across Genie surfaces, while topic 12 shows how a separate agent can add Genie One through an approved capability.

## 5. Guided walkthrough

1. In Catalog Explorer, open the catalog and personal schema from the notebook widgets, select `orders`, and inspect its description and column comments. Confirm that the table and comments identify the data as synthetic and define paid orders as revenue.
2. Observe any certification label/status; do not certify this synthetic scratch table. Record if a control is unavailable.
3. Open Genie One from the workspace navigation. If `orders` is discoverable to your identity, ask “What was the monthly paid revenue in EUR?” Compare the answer with the topic 03 sanity query: EUR 100 for January, EUR 250 for February, and EUR 120 for April 2026. Review any generated SQL/citations the UI displays; if SQL is shown, check that it filters to `status = 'paid'`. Record unavailable features rather than assuming the table comment was used.
4. In a separate notebook or SQL editor, open Genie Code and ask it to explain the `orders` definition or draft a query for monthly paid revenue. Review generated code before running it. Genie Code is a coding/data assistant; Genie One is the simplified data interaction interface. Summarize what each product showed using only the course's synthetic data and without workspace-specific names or IDs.
5. Compare only what you directly observed. Genie One and Genie Code search the same Genie Ontology: modeled knowledge is governed context you define through Unity Catalog semantics (for example metric views, domains, Pages, certification); learned knowledge is snippets extracted from assets and usage. What context is surfaced or usable can still vary by product surface, feature, permissions, and workspace configuration. Summarize discrepancies without copying workspace-specific names, IDs, or data; otherwise mark your conflict as hypothetical. Do not assume a table comment alone is modeled ontology context.
6. Do not certify the synthetic scratch table. Explain that its generated sample rows are not quality-reviewed, authoritative business data.

## Check your work

The notebook inventory is complete. Your notes distinguish inspected Genie One output from Genie Code assistance, and document unavailable UI features without treating their absence as a failure.

Show which observations came from Genie One, Genie Code and the direct reference SQL. Distinguish a confirmed query difference from a hypothesized source conflict. Record the availability of each surface and explain the certification choice.

## Deliverable

Record a summary of the Genie One answer/SQL review, the separate Genie Code observation, a real or clearly hypothetical discrepancy, and why synthetic scratch data must not be certified. Use only the course's synthetic data; omit workspace-specific names, IDs, and non-synthetic output.

## Cleanup

This is an inspection exercise and creates no new objects. Keep `orders` until all dependent labs are complete; use topic 03's cleanup instructions when it is safe to remove.
