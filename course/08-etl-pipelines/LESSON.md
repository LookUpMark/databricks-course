# Assignment 08 — Medallion ETL

[Worked example](solution.py)

## Learning goals

- Trace raw events through the bronze, silver and gold contracts.
- Explain keys, reruns, corrections and Delta snapshot history.
- Design a production ingestion checkpoint and define how to verify output quality.

## Before you start

Open the [assignment notebook](databricks_notebook_source.py), set its `catalog` and `schema` widgets to your pre-created writable scratch schema, then run the cells in order. The notebook creates sample tables in that schema; verify the widget values before executing write cells. Any `<catalog>` and `<schema>` shown in example table names stand for those widget values; replace them and omit the angle brackets.

## 1. Why the three layers are different

Medallion layers are data contracts, not merely three table names. Bronze preserves the incoming representation for audit and replay; silver converts that representation into valid, typed, deduplicated records; gold exposes a business-level result for downstream use.

| Layer | In this exercise | Main design question |
|---|---|---|
| Bronze | One raw JSON string per previously unseen event_id. | Can the original event be inspected or replayed? |
| Silver | Parse JSON, cast types, trim names, reject invalid fields, and keep the latest valid event per customer id. | Which records are valid, and how do duplicates or corrections resolve? |
| Gold | One total_amount per customer, upserted with MERGE. | What stable business result should analysts consume? |

MERGE is used in two places for different reasons: bronze inserts an event only when its event_id is new; gold updates a customer total when the key already exists and inserts it otherwise. Silver is overwritten from the full bronze input for this small fixed dataset. Production incremental pipelines need an explicit policy for late events, deletes, and aggregate corrections.

When silver's latest-per-key rule moves into a Lakeflow pipeline, the AUTO CDC flow is the declarative form of that policy: you declare the key columns and the ordering column — the counterpart of this lab's timestamp-plus-event-ID tie-break — and the pipeline resolves repeated, out-of-order, and delete-flagged records against the stored state, which hand-written MERGE logic is easy to get subtly wrong on. See [the AUTO CDC APIs](https://docs.databricks.com/aws/en/ldp/cdc).

### Versions and streaming state

Each Delta write creates a table version. DESCRIBE HISTORY lists versions newest first, and VERSION AS OF reads a prior snapshot while the required log and data files remain available. Time travel is for recent analysis and recovery, not a long-term backup; table retention and VACUUM can remove old files.

Auto Loader separates two durable records: schemaLocation tracks the inferred/evolving source schema, while checkpointLocation tracks stream progress and state. They should be stable and unique for each ingestion stream. Lakeflow pipelines manage this state for supported Auto Loader use; this lab only sketches the architecture and does not start a stream.

See [Delta table history and time travel](https://docs.databricks.com/aws/en/tables/history), [MERGE](https://docs.databricks.com/aws/en/delta/merge), and [Auto Loader schema tracking](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema).

Further viewing: a [deep dive on Spark Declarative Pipelines](https://www.youtube.com/watch?v=26cCZvJjSsw) by a Databricks distinguished engineer walks streaming tables, expectations, AUTO CDC, and pipeline recovery against the medallion pattern this assignment implements in batch form.

## 2. Follow each event into the final result

Bronze keeps the raw JSON and extracts `event_id` only to match an existing record. This preserves even malformed business fields for inspection. Silver parses and casts the data, rejects records with missing or invalid required values, trims names and chooses the most recent valid row per customer. It breaks a tie in timestamp using descending event ID. The grouping key changes between layers, from event identity in bronze to customer identity in silver.

| Input | What happens in silver | Effect on gold |
|---|---|---|
| `e1`, customer `c1`, amount 100.5 | Valid and superseded by the later `e3`. | Its amount leaves the current snapshot. |
| `e2`, customer `c2`, amount 200.0 | Latest valid row for `c2`. | `c2` has 200.0. |
| `e3`, customer `c1`, amount 110.0 | Latest valid row for `c1`. | `c1` has 110.0. |
| `e4`, invalid ID, amount and timestamp | Excluded from the valid set. | No customer total changes. |

The gold sum is applied to the current silver rows. In this example each customer has one current row, so the result is that row's amount. To build a lifetime transaction total, silver would need a different grain and gold would need to aggregate all eligible distinct transactions. Write the expected grain and semantics before designing dashboards or downstream jobs.

## 3. Distinguish a replay from a correction

Run the same inputs twice and compare logical results. Bronze inserts records only when the event key is new, silver recomputes from the full bronze state, and gold inserts or updates keyed totals. This design handles the supplied repeat input. If the same `event_id` arrives with a changed payload, the current bronze match preserves the earlier record. A production design must define how to receive corrections and what constitutes a new record.

The gold merge has insert and update clauses. A customer who disappears from the upstream snapshot will not automatically disappear from the target. Choose an explicit deletion or reconciliation rule if that requirement exists. For malformed records, keep a reject reason and an auditable reference to the original input. Decide whether to isolate individual invalid rows or reject the batch if a bad-data threshold is exceeded.

In a Lakeflow pipeline, silver's manual rejection becomes an expectation: a SQL row condition with a policy attached. Expectations can track the invalid count, drop invalid rows while reporting how many were dropped, or fail the update outright. Dropping through an expectation is preferred to a silent filter because the pipeline surfaces dropped-row counts, and a failing expectation can point back at the offending input row. See [pipeline expectations](https://docs.databricks.com/aws/en/ldp/expectations).

The notebook captures the bronze version before the merge. On a clean first run the comparison is zero rows before versus four after. A repeated input can yield four before and after even if the notebook runs successfully. Use table history to identify the relevant write and validate the snapshots while retained files are available.

## 4. Design the transition to streaming

Auto Loader discovers incoming files. Configure a durable state location per stream for source schema evolution and schema inference, and a checkpoint for progress and recovery. Use separate subpaths such as `/Volumes/<catalog>/<schema>/playbook_files/autoloader/schemas/bronze_events` and `/Volumes/<catalog>/<schema>/playbook_files/autoloader/checkpoints/bronze_events`. The chosen pipeline identity needs access to its input, state paths and target tables.

A production bronze replaces the simulated input of this lab with a stream read through `spark.readStream.format("cloudFiles")`, using schema inference and evolution and a checkpoint location per stream.

When deploying, inspect whether the target environment resolves the correct source, schema and checkpoint locations. Use the same checkpoint for an expected restart of an existing stream. Changing or removing it changes the recovery assumptions, so plan a full replay or migration if you intentionally start fresh. Write a recovery scenario for a duplicate file and a late correction. For each, state what bronze preserves, what silver accepts, and what gold reports.

A streaming table rerun processes only new data: each input row is read once even if the query definition changes, unlike this lab's recompute of silver from all of bronze. Applying new logic to existing data requires an explicit full refresh, which truncates the streaming table, clears the checkpoints, and reprocesses whatever history the source still retains, so a full refresh cannot recover data the source has already dropped. See [full refresh for streaming tables](https://docs.databricks.com/aws/en/ldp/full-refresh-st).

Track batch input, accepted and rejected rows, duplicate handling and the freshness of the current aggregate. The keys, grain and counts in this lab provide the initial checks. Topic 09 uses a job and a pipeline dependency graph to make similar transformations observable across a deployed run.

## 5. Guided walkthrough

1. Run **Exercise 1 — bronze: raw data as it lands**. It creates `<catalog>.<schema>.bronze_events` and inserts only unseen `event_id` values. Inspect the row count and confirm the original JSON is preserved in `raw`.
2. Run **Exercise 2 — silver: clean, dedupe, type**. It writes `<catalog>.<schema>.silver_events`; review type casting, invalid-record filtering, whitespace trimming, and keeping the latest valid event per `id`. Compare its count and schema with bronze.
3. Run **Exercise 3 — gold: MERGE into aggregate**. It upserts per-customer totals into `<catalog>.<schema>.gold_customer_totals`. Confirm the aggregate output and note the logical table name and row count.
4. Run the time-travel cell and compare the row counts. The cell captures the bronze version and queries it for you; no manual SQL is needed. On a first run in an empty lab schema, the saved bronze version has zero rows and the current version has four. On a rerun with the same events, both have four. If you write a manual `VERSION AS OF` query, replace `<saved-version>` with the integer version you recorded and omit the angle brackets.
5. Read the Auto Loader note. For production, identify a durable checkpoint location unique to the stream; do not use a temporary local path. State the `schemaLocation` and `checkpointLocation` path templates under the [topic 02 volume](../02-unity-catalog/LESSON.md) named `playbook_files` and the pipeline identity permissions (`READ VOLUME`, `WRITE VOLUME`). Keep `<catalog>` and `<schema>` as placeholders in saved notes. This is a design exercise only; do not configure or run Auto Loader.
6. Add a Markdown cell with the three logical table names (`bronze_events`, `silver_events`, and `gold_customer_totals`), their synthetic row counts, and the proposed checkpoint path template. On a clean first run, expect 4 bronze, 2 silver, and 2 gold rows.

## Check your work

All three medallion layers exist, silver is cleaned/deduplicated, gold contains the expected aggregate, and time travel reads an earlier version.

On a clean seed run expect 4 bronze, 2 silver, and 2 gold rows. Check `c1 = 110.0` and `c2 = 200.0`, explain the filtered and superseded rows, and identify which version was queried before the write.

## Deliverable

Record the three logical table names and synthetic row counts, plus one sentence with the Auto Loader checkpoint path template. Do not include your actual catalog or schema names.

## Cleanup

Delete only assignment tables you own; dropping a table removes its accessible Delta history.
