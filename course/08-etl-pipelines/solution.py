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
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a markdown cell: the three logical table names, synthetic row counts, and where the
# MAGIC checkpoint would live. Keep `<catalog>` and `<schema>` placeholders.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Worked deliverable (example)
# MAGIC
# MAGIC The notebook prints live row counts for `<catalog>.<schema>.bronze_events`, `silver_events`, and `gold_customer_totals`; use those values from your run. The deterministic source event IDs and MERGE make reruns idempotent: expected counts are 4 bronze raw events, 2 valid unique customers in silver, and 2 customer totals in gold.
# MAGIC
# MAGIC On the first run, the captured bronze version has zero rows and the current table has four. On a rerun, both have four because the merge only inserts new event IDs. Capture the Delta version before modifying a table, then query `VERSION AS OF` that recorded version; `DESCRIBE HISTORY` after a write returns the new latest version and is not a before/after comparison. Architecture design only: use the existing topic 02 `/Volumes/{catalog}/{schema}/playbook_files` Volume and grant the pipeline identity `READ VOLUME` and `WRITE VOLUME`. Persist `cloudFiles.schemaLocation` and `checkpointLocation` in separate durable subpaths, unique to the stream (for example `.../autoloader/schemas/bronze_events` and `.../autoloader/checkpoints/bronze_events`). Checkpoints retain source offsets/state and support recovery; exactly-once outcome depends on the source/sink and idempotent writes. Do not configure or run Auto Loader in this lab.
# MAGIC
# MAGIC Cleanup: remove only these three assignment tables if you own them and have saved any desired history; dropping a table also removes its accessible history.
