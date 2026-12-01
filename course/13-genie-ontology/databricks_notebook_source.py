# Databricks notebook source
# Assignment 13 - Genie Ontology (context layer for AI agents).
# Inventories synthetic UC data and inspects metadata that can inform Genie One.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 13 — Genie Ontology
# MAGIC
# MAGIC **Goal**: inspect data metadata and the shared Genie Ontology used by Genie One and Genie Code.
# MAGIC
# MAGIC The synthetic data and comments below are examples only; they do not establish that
# MAGIC Genie will use them or that the table is certified or production quality.
# MAGIC

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Explain which kinds of governed and learned knowledge contribute to Genie context.
# MAGIC - Compare what Genie One and Genie Code can actually show for the same synthetic definition.
# MAGIC - Design an owned metric definition and a verification process for its consumers.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Complete topic 03 and enter the same scratch `catalog` and `schema`. The notebook reads the table and metadata. Use Genie One and Genie Code if your workspace and identity expose them. Record availability separately for each surface.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Modeled knowledge and learned knowledge
# MAGIC
# MAGIC | Modeled | Learned |
# MAGIC |---|---|
# MAGIC | Explicit, governed concepts: metric views for measures, domains for organization, Pages for business definitions, and certification for reviewed assets. | Automatically maintained snippets from eligible dashboards, SQL queries, Genie Agents, and usage. |
# MAGIC | Business-critical definitions are deliberately authored and governed. | Useful signals, but they can be stale or conflict with a modeled definition. |
# MAGIC
# MAGIC Modeled knowledge is generally more authoritative when sources conflict. You cannot directly
# MAGIC edit learned snippets; improve the source asset or define the critical concept as modeled
# MAGIC knowledge. Genie One and Genie Code search the shared ontology, but they do not necessarily
# MAGIC expose the same context. Genie Search content is currently used by Genie One, not Genie Code.
# MAGIC
# MAGIC In this lab, inspect the orders comments and compare what the two surfaces actually show.
# MAGIC Do not assume the comment was retrieved, do not create a Page or metric view, and do not
# MAGIC certify the synthetic table.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Give each kind of knowledge a job
# MAGIC
# MAGIC Consider “monthly paid revenue in EUR.” The table comment can tell analysts what `amount` and `status` mean. A metric view could define the paid revenue calculation and a compatible order month dimension. A Page could define the term and link to that governed measure. A domain can place the relevant objects with other data owned by the same part of the organization. These artifacts solve different parts of the discovery and reuse problem.
# MAGIC
# MAGIC Learned context can reflect how existing queries and dashboards access a dataset. It can help the system locate familiar usage, but an older dashboard may show a prior definition. Consider an example where a report once summed all order amounts and a later agreed measure filters to paid orders. Document the approved semantics, update or retire the outdated asset through its owner, and review the observed answer again. A learned snippet is generated from its source and has no independent editing workflow.
# MAGIC
# MAGIC Certification signals governance review of a particular asset. Set criteria for ownership, source quality, checks and maintenance before using it. In this inspection exercise the rows are deliberately synthetic, so their comments illustrate intent without representing an approved business asset. Leave the scratch data uncertified. [Genie Ontology](https://docs.databricks.com/aws/en/genie/genie-ontology/)

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Compare product surfaces with the same reference
# MAGIC
# MAGIC Use the same namespace and reporting question in both surfaces where possible. Record whether the surface could resolve the table, whether it showed supporting context, and whether it emitted valid read SQL. Genie One can answer a data question and expose evidence depending on its mode and configuration. Genie Code can draft or explain a query in a notebook or SQL editor. Review code before execution and keep each product's observed behavior separate.
# MAGIC
# MAGIC | Review question | Evidence to record |
# MAGIC |---|---|
# MAGIC | Was the table discoverable? | Which authorized source the surface identified, or that none was visible. |
# MAGIC | Was paid revenue calculated correctly? | The `status = 'paid'` predicate and the expected reference amounts when SQL or results were shown. |
# MAGIC | Was the source of the definition visible? | Actual SQL, citation, or displayed context. Attribute only what you can observe. |
# MAGIC | Did the two surfaces differ? | The difference in output, permissions, configured context or feature availability. |
# MAGIC
# MAGIC If a surface returns all orders as revenue, inspect the queries and rerun with the precise phrase “paid revenue.” Compare against January EUR 100, February EUR 250 and April EUR 120 in 2026. If the answer changes, record the prompt and query differences. Without displayed sources, describe an apparent conflict as an observation or hypothesis. Matching the seed result is evidence about the answer and doesn't identify which internal context was used.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Plan how to publish a maintained definition
# MAGIC
# MAGIC For a governed release of a real measure, first identify the definition owner and the authoritative source. Write the intended measure, reporting grain, date field, units, exclusions and assumptions. For paid revenue, include how refunds are represented, whether they ever reduce the total, and how the business wants months with no paid rows displayed. Select a metric view for reusable semantics and a Page for human-readable explanation where appropriate.
# MAGIC
# MAGIC Review the required access for readers before publishing. Offer a small set of approved questions spanning a total, a grouping, and a field absent from the source. Compare Genie behavior after changes to the governed definition or downstream reports. Run the review with the intended identity so a data access issue is distinguishable from a semantics issue. If older assets still express a conflicting definition, identify the impacted consumers and plan how to replace or deprecate those assets.
# MAGIC
# MAGIC The assignment deliverable is the inspection and this release plan. Topic 03 configured a single Genie Agent with selected data. This topic examines how governed context can be shared across Genie surfaces, while topic 12 shows how a separate agent can add Genie One through an approved capability.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Set the widgets for topic 03 and run the inventory and comment cells. In **Catalog**, open the `orders` table and compare its descriptions and any certification status with the notebook.
# MAGIC 2. In **Genie One**, if available and authorized, ask for monthly paid revenue in EUR. Review the shown SQL or citations and compare with the topic 03 reference query.
# MAGIC 3. In a notebook or SQL editor, ask **Genie Code** to draft a read query for the same metric. Check the source, paid predicate and month grouping before running generated code.
# MAGIC 4. Fill out the comparison above. State which evidence was shown and which feature or dataset was unavailable if you could not complete one path.
# MAGIC 5. Draft the measure and evidence requirements for a production definition without modifying or certifying the assignment table.

# COMMAND ----------
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()

import re

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not _IDENTIFIER.fullmatch(catalog) or not _IDENTIFIER.fullmatch(schema):
    raise ValueError(
        "Set catalog and schema widgets to simple Unity Catalog identifiers before inspecting topic 03 data."
    )

# COMMAND ----------
# MAGIC %md
# MAGIC ## Lesson recap
# MAGIC
# MAGIC | Layer | Source | Authority |
# MAGIC |---|---|---|
# MAGIC | **Genie One** | Simplified interface for business users to interact with data assets | Searches the shared Genie Ontology |
# MAGIC | **Genie Code** | Coding and data assistant for technical practitioners | Searches the shared Genie Ontology; inspect generated code before running |
# MAGIC
# MAGIC The ontology combines modeled knowledge (governed context you define through Unity Catalog
# MAGIC semantics) and learned knowledge (snippets extracted from assets and usage). Observe each
# MAGIC response separately: context surfaced can vary by product surface, feature, permissions,
# MAGIC and workspace configuration, even though both search the same ontology.
# MAGIC
# COMMAND ----------
# DBTITLE 1,Inspect the topic 03 table and its comments
src = f"`{catalog}`.`{schema}`"
spark.sql(f"SHOW TABLES IN {src}").show(truncate=False)
spark.sql(f"SHOW VIEWS IN {src}").show(truncate=False)
spark.sql(f"DESCRIBE TABLE EXTENDED {src}.orders").show(80, truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Show which observations came from Genie One, Genie Code and the direct reference SQL. Distinguish a confirmed query difference from a hypothesized source conflict. Record the availability of each surface and explain the certification choice.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC In the UI:
# MAGIC
# MAGIC 1. Catalog → your personal schema (from the widgets) → inspect `orders`; do not certify synthetic data.
# MAGIC 2. Review the data access and visible context controls; record any limitation.
# MAGIC 3. Ask Genie One a question (e.g. "monthly revenue") and inspect any available SQL or citations.
# MAGIC 4. Inspect Genie Code separately as an authoring assistant. Genie One and Genie Code search
# MAGIC    the same ontology, but the context shown/used can vary by surface, feature, permissions,
# MAGIC    and workspace configuration.
# MAGIC
# MAGIC Replace this cell's text with a summary: modeled assets, learned-only assets, one
# MAGIC real or clearly hypothetical discrepancy, and why synthetic scratch data must not be certified.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the topic 03 source for the dependent assignments. This inspection itself requires no cleanup. Follow topic 03's instructions when the shared synthetic table is no longer needed.
