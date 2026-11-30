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
