# Databricks notebook source
# Assignment 08 - ETL Pipelines (medallion architecture).
# Simulates bronze -> silver -> gold on small JSON data, exercising Delta
# features: MERGE and time travel.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 08 — ETL Pipelines
# MAGIC
# MAGIC **Goal**: build a mini medallion pipeline and use Delta's core features.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Trace raw events through the bronze, silver and gold contracts.
# MAGIC - Explain keys, reruns, corrections and Delta snapshot history.
# MAGIC - Design a production ingestion checkpoint and define how to verify output quality.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Use a personal Unity Catalog schema with create, write and read access. Enter `catalog` and `schema`. The notebook writes `bronze_events`, `silver_events`, and `gold_customer_totals`. For the Auto Loader design use the Volume from topic 02.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Follow each event into the final result
# MAGIC
# MAGIC Bronze keeps the raw JSON and extracts `event_id` only to match an existing record. This preserves even malformed business fields for inspection. Silver parses and casts the data, rejects records with missing or invalid required values, trims names and chooses the most recent valid row per customer. It breaks a tie in timestamp using descending event ID. The grouping key changes between layers, from event identity in bronze to customer identity in silver.
# MAGIC
# MAGIC | Input | What happens in silver | Effect on gold |
# MAGIC |---|---|---|
# MAGIC | `e1`, customer `c1`, amount 100.5 | Valid and superseded by the later `e3`. | Its amount leaves the current snapshot. |
# MAGIC | `e2`, customer `c2`, amount 200.0 | Latest valid row for `c2`. | `c2` has 200.0. |
# MAGIC | `e3`, customer `c1`, amount 110.0 | Latest valid row for `c1`. | `c1` has 110.0. |
# MAGIC | `e4`, invalid ID, amount and timestamp | Excluded from the valid set. | No customer total changes. |
# MAGIC
# MAGIC The gold sum is applied to the current silver rows. In this example each customer has one current row, so the result is that row's amount. To build a lifetime transaction total, silver would need a different grain and gold would need to aggregate all eligible distinct transactions. Write the expected grain and semantics before designing dashboards or downstream jobs.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Distinguish a replay from a correction
# MAGIC
# MAGIC Run the same inputs twice and compare logical results. Bronze inserts records only when the event key is new, silver recomputes from the full bronze state, and gold inserts or updates keyed totals. This design handles the supplied repeat input. If the same `event_id` arrives with a changed payload, the current bronze match preserves the earlier record. A production design must define how to receive corrections and what constitutes a new record.
# MAGIC
# MAGIC The gold merge has insert and update clauses. A customer who disappears from the upstream snapshot will not automatically disappear from the target. Choose an explicit deletion or reconciliation rule if that requirement exists. For malformed records, keep a reject reason and an auditable reference to the original input. Decide whether to isolate individual invalid rows or reject the batch if a bad-data threshold is exceeded.
# MAGIC
# MAGIC The notebook captures the bronze version before the merge. On a clean first run the comparison is zero rows before versus four after. A repeated input can yield four before and after even if the notebook runs successfully. Use table history to identify the relevant write and validate the snapshots while retained files are available.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Design the transition to streaming
# MAGIC
# MAGIC Auto Loader discovers incoming files. Configure a durable state location per stream for source schema evolution and schema inference, and a checkpoint for progress and recovery. Use separate subpaths such as `/Volumes/<catalog>/<schema>/playbook_files/autoloader/schemas/bronze_events` and `/Volumes/<catalog>/<schema>/playbook_files/autoloader/checkpoints/bronze_events`. The chosen pipeline identity needs access to its input, state paths and target tables.
# MAGIC
# MAGIC When deploying, inspect whether the target environment resolves the correct source, schema and checkpoint locations. Use the same checkpoint for an expected restart of an existing stream. Changing or removing it changes the recovery assumptions, so plan a full replay or migration if you intentionally start fresh. Write a recovery scenario for a duplicate file and a late correction. For each, state what bronze preserves, what silver accepts, and what gold reports.
# MAGIC
# MAGIC Track batch input, accepted and rejected rows, duplicate handling and the freshness of the current aggregate. The keys, grain and counts in this lab provide the initial checks. Topic 09 uses a job and a pipeline dependency graph to make similar transformations observable across a deployed run.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Enter your scratch `catalog` and `schema`. Run the bronze step and identify four raw JSON rows on a clean run.
# MAGIC 2. Run silver and identify the parsing and validation rules. Explain why `e4` is excluded and `e3` is selected over `e1`.
# MAGIC 3. Run gold and compare its customer totals with the table above. Run the time-travel cell and compare the earlier and current bronze versions.
# MAGIC 4. Describe what would happen on a rerun with the same four inputs and what would happen with a corrected payload reusing `e1`.
# MAGIC 5. Design separate state paths for a real ingestion stream, using the topic 02 Volume. State the expected permissions and keep this step at the design stage.

# COMMAND ----------
# MAGIC %md
# MAGIC ## The data contract at each layer
# MAGIC
# MAGIC | Layer | What this exercise does | Why it exists |
# MAGIC |---|---|---|
# MAGIC | Bronze | Keeps the original JSON and inserts only new event_id values. | Audit the input and retain a replayable source record. |
# MAGIC | Silver | Parses fields, casts types, trims names, filters invalid rows, and keeps the latest valid event per id. | Give downstream consumers clean, typed records with an explicit duplicate rule. |
# MAGIC | Gold | Aggregates the current silver rows and merges one total per customer. | Publish a compact result for analysis. |
# MAGIC
# MAGIC The bronze MERGE deduplicates by event_id. The gold MERGE upserts by customer id. They use
# MAGIC MERGE for different keys and purposes. In production, decide how late events, corrected
# MAGIC events, deletes, and changed aggregate logic should affect existing gold rows.
# MAGIC
# MAGIC Delta versions are snapshots created by writes. VERSION AS OF can read an older snapshot
# MAGIC only while both the table log and its old data files remain available; history is not a
# MAGIC backup. In an Auto Loader design, schemaLocation tracks source schema evolution and
# MAGIC checkpointLocation tracks stream progress/state. This lab does not run a stream.

# COMMAND ----------
import re

dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set catalog and schema widgets to your pre-created writable Unity Catalog schema.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("catalog and schema must be simple Unity Catalog identifiers (letters, digits, underscores).")
scratch = f"`{catalog}`.`{schema}`"

# COMMAND ----------
# DBTITLE 1,Exercise 1 — bronze: raw data as it lands
import json

from pyspark.sql import Window
from pyspark.sql import functions as F

raw_records = [
    {"event_id": "e1", "id": "c1", "name": "  Alice ", "amount": "100.5", "ts": "2026-01-01T10:00:00"},
    {"event_id": "e2", "id": "c2", "name": "Bob", "amount": "200.0", "ts": "2026-01-02T11:00:00"},
    {"event_id": "e3", "id": "c1", "name": "Alice", "amount": "110.0", "ts": "2026-01-03T09:30:00"},
    {"event_id": "e4", "id": None, "name": "bad", "amount": "x", "ts": "not-a-date"},
]
bronze_path = f"{scratch}.bronze_events"
source = spark.createDataFrame([(json.dumps(row),) for row in raw_records], "raw STRING")
spark.sql(f"CREATE TABLE IF NOT EXISTS {bronze_path} (raw STRING) USING DELTA")
bronze_version = spark.sql(f"DESCRIBE HISTORY {bronze_path}").collect()[0]["version"]
# Extract the event ID for matching while keeping the original JSON string.
source.createOrReplaceTempView("incoming_events")
spark.sql(f"""
MERGE INTO {bronze_path} AS target
USING incoming_events AS source
ON get_json_object(target.raw, '$.event_id') = get_json_object(source.raw, '$.event_id')
WHEN NOT MATCHED THEN INSERT (raw) VALUES (source.raw)
""")
print(f"Bronze rows: {spark.table(bronze_path).count()}")
spark.table(bronze_path).show(truncate=False)

# COMMAND ----------
# DBTITLE 1,Exercise 2 — silver: clean, dedupe, type
silver = (
    spark.table(bronze_path)
    .select(F.from_json("raw", "event_id STRING, id STRING, name STRING, amount STRING, ts STRING").alias("j"))
    .select("j.*")
    .withColumn("amount", F.expr("try_cast(amount AS DOUBLE)"))
    .withColumn("ts", F.expr("try_cast(ts AS TIMESTAMP)"))
    .filter(F.col("id").isNotNull() & F.col("amount").isNotNull())
    .withColumn("name", F.trim("name"))
    .filter(F.col("ts").isNotNull())
    .withColumn(
        "rank", F.row_number().over(Window.partitionBy("id").orderBy(F.col("ts").desc(), F.col("event_id").desc()))
    )
    .filter(F.col("rank") == 1)
    .drop("rank")
)
silver_df = silver  # keep for the MERGE below
silver_df.write.format("delta").mode("overwrite").saveAsTable(f"{scratch}.silver_events")
print(f"Silver rows: {silver_df.count()}")
spark.table(f"{scratch}.silver_events").show(truncate=False)

# COMMAND ----------
# DBTITLE 1,Exercise 3 — gold: MERGE into aggregate
totals = silver_df.groupBy("id").agg(F.sum("amount").alias("total_amount"))
gold = f"{scratch}.gold_customer_totals"
spark.sql(f"""
CREATE TABLE IF NOT EXISTS {gold} (id STRING, total_amount DOUBLE)
USING DELTA
""")

totals.createOrReplaceTempView("totals")
spark.sql(f"""
MERGE INTO {gold} g USING totals t ON g.id = t.id
WHEN MATCHED THEN UPDATE SET g.total_amount = t.total_amount
WHEN NOT MATCHED THEN INSERT (id, total_amount) VALUES (t.id, t.total_amount)
""")
print(f"Gold rows: {spark.table(gold).count()}")
spark.table(gold).show(truncate=False)

# COMMAND ----------
# DBTITLE 1,Exercise 4 — time travel
print(f"Bronze version captured before this run's merge: {bronze_version}")
previous_bronze = spark.sql(f"SELECT * FROM {bronze_path} VERSION AS OF {bronze_version}")
print(f"Bronze rows before this run: {previous_bronze.count()}")
print(f"Bronze rows after this run: {spark.table(bronze_path).count()}")
previous_bronze.show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Exercise 5 (documented) — production bronze with Auto Loader
# MAGIC
# MAGIC Replace the simulated ingestion with `spark.readStream.format("cloudFiles")`,
# MAGIC schema inference/evolution, and a **checkpoint location** per stream
# MAGIC (e.g. `/Volumes/{catalog}/{schema}/playbook_files/autoloader/checkpoints/bronze_events`). This is architecture design only; do not configure or run Auto Loader in this lab.
# MAGIC A checkpoint stores offsets and state for recovery; it does not by itself guarantee end-to-end exactly-once behavior. Use the existing topic 02 `/Volumes/{catalog}/{schema}/playbook_files` Volume; the pipeline identity needs `READ VOLUME` and `WRITE VOLUME`. Keep `cloudFiles.schemaLocation` and `checkpointLocation` in separate durable paths unique to the stream, for example `/Volumes/{catalog}/{schema}/playbook_files/autoloader/schemas/bronze_events` and `/Volumes/{catalog}/{schema}/playbook_files/autoloader/checkpoints/bronze_events`. Configure source and sink idempotently, and do not delete the checkpoint to "reset" a stream without understanding replay effects.
# MAGIC

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC On a clean seed run expect 4 bronze, 2 silver, and 2 gold rows. Check `c1 = 110.0` and `c2 = 200.0`, explain the filtered and superseded rows, and identify which version was queried before the write.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a markdown cell: the three logical table names, synthetic row counts, and where the
# MAGIC checkpoint would live. Keep `<catalog>` and `<schema>` placeholders.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Save the counts, example rows and previous version observation. Remove only the three assignment tables in your scratch schema when authorized. Keep the shared exercise Volume for topic 10.
