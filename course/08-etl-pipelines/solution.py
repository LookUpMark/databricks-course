# Databricks notebook source
# Assignment 08 — ETL Pipelines (medallion architecture).
# Simulates bronze -> silver -> gold on small JSON data, exercising Delta
# features: MERGE and time travel.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 08 — worked solution
# MAGIC
# MAGIC Set the two widgets to your scratch schema and run the cells: the pipeline code with the expected output of each, then an example deliverable and the example design answer.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
import re

# Creates the two empty text widgets that name the scratch schema of every table below.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: none. An empty widget, or a `catalog` or `schema` that is not a simple identifier, raises `ValueError`.

# COMMAND ----------
# DBTITLE 1,Read and validate the widget values
# Stops the notebook on an empty widget or on a name that is not a simple identifier, before any table is written.
catalog = dbutils.widgets.get("catalog").strip()
schema = dbutils.widgets.get("schema").strip()
# A simple identifier: a letter or an underscore first, then letters, digits and underscores.
identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
if not catalog or not schema:
    raise ValueError("Set catalog and schema widgets to your pre-created writable Unity Catalog schema.")
if not identifier.fullmatch(catalog) or not identifier.fullmatch(schema):
    raise ValueError("catalog and schema must be simple Unity Catalog identifiers (letters, digits, underscores).")
# The quoted namespace that prefixes every table name below.
scratch = f"`{catalog}`.`{schema}`"

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output on a clean first run: `Bronze rows: 4`, then four rows that each keep their original JSON string in `raw`.

# COMMAND ----------
# DBTITLE 1,Exercise 1 — bronze: raw data as it lands
import json

from pyspark.sql import Window
from pyspark.sql import functions as F

# Four synthetic events; e4 has no customer id and carries a malformed amount and timestamp.
raw_records = [
    {"event_id": "e1", "id": "c1", "name": "  Alice ", "amount": "100.5", "ts": "2026-01-01T10:00:00"},
    {"event_id": "e2", "id": "c2", "name": "Bob", "amount": "200.0", "ts": "2026-01-02T11:00:00"},
    {"event_id": "e3", "id": "c1", "name": "Alice", "amount": "110.0", "ts": "2026-01-03T09:30:00"},
    {"event_id": "e4", "id": None, "name": "bad", "amount": "x", "ts": "not-a-date"},
]
bronze_path = f"{scratch}.bronze_events"
source = spark.createDataFrame([(json.dumps(row),) for row in raw_records], "raw STRING")
spark.sql(f"CREATE TABLE IF NOT EXISTS {bronze_path} (raw STRING) USING DELTA")
# Saves the newest table version now, before the merge; the time-travel cell reads it back.
bronze_version = spark.sql(f"DESCRIBE HISTORY {bronze_path}").collect()[0]["version"]
# Extract the event ID for matching while keeping the original JSON string.
source.createOrReplaceTempView("incoming_events")
# MERGE keyed on event_id: inserts an event that is not stored yet, and leaves the stored rows unchanged.
spark.sql(f"""
MERGE INTO {bronze_path} AS target
USING incoming_events AS source
ON get_json_object(target.raw, '$.event_id') = get_json_object(source.raw, '$.event_id')
WHEN NOT MATCHED THEN INSERT (raw) VALUES (source.raw)
""")
print(f"Bronze rows: {spark.table(bronze_path).count()}")
spark.table(bronze_path).show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: `Silver rows: 2`, one row per customer: `e3` for `c1` with 110.0, and `e2` for `c2` with 200.0.

# COMMAND ----------
# DBTITLE 1,Exercise 2 — silver: clean, dedupe, type
silver = (
    spark.table(bronze_path)
    # Parses the JSON string into its five fields, all as strings.
    .select(F.from_json("raw", "event_id STRING, id STRING, name STRING, amount STRING, ts STRING").alias("j"))
    .select("j.*")
    # Casts amount and ts: try_cast gives NULL, not an error, for a value that does not convert.
    .withColumn("amount", F.expr("try_cast(amount AS DOUBLE)"))
    .withColumn("ts", F.expr("try_cast(ts AS TIMESTAMP)"))
    # Drops the invalid rows: a missing customer id, or an amount or a timestamp that stayed NULL.
    .filter(F.col("id").isNotNull() & F.col("amount").isNotNull())
    .withColumn("name", F.trim("name"))
    .filter(F.col("ts").isNotNull())
    # Numbers the valid rows of each id, latest event first; on an equal ts the highest event_id comes first.
    .withColumn(
        "rank", F.row_number().over(Window.partitionBy("id").orderBy(F.col("ts").desc(), F.col("event_id").desc()))
    )
    # Keeps number 1, the latest valid event of each customer, and drops the helper column.
    .filter(F.col("rank") == 1)
    .drop("rank")
)
silver_df = silver  # keep for the MERGE below
# Overwrites silver from the whole bronze table on each run, with no merge.
silver_df.write.format("delta").mode("overwrite").saveAsTable(f"{scratch}.silver_events")
print(f"Silver rows: {silver_df.count()}")
spark.table(f"{scratch}.silver_events").show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: `Gold rows: 2`, with `c1 = 110.0` and `c2 = 200.0`.

# COMMAND ----------
# DBTITLE 1,Exercise 3 — gold: MERGE into aggregate
# One row per customer id: the sum of the current silver amounts, named total_amount.
totals = silver_df.groupBy("id").agg(F.sum("amount").alias("total_amount"))
gold = f"{scratch}.gold_customer_totals"
spark.sql(f"""
CREATE TABLE IF NOT EXISTS {gold} (id STRING, total_amount DOUBLE)
USING DELTA
""")

totals.createOrReplaceTempView("totals")
# MERGE keyed on the customer id: updates the total of a customer already in gold, inserts the others.
spark.sql(f"""
MERGE INTO {gold} g USING totals t ON g.id = t.id
WHEN MATCHED THEN UPDATE SET g.total_amount = t.total_amount
WHEN NOT MATCHED THEN INSERT (id, total_amount) VALUES (t.id, t.total_amount)
""")
print(f"Gold rows: {spark.table(gold).count()}")
spark.table(gold).show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output on a clean first run: `Bronze version captured before this run's merge: <saved-version>`, then `Bronze rows before this run: 0` and `Bronze rows after this run: 4`. On a second run over the same events, both counts read 4.

# COMMAND ----------
# DBTITLE 1,Exercise 4 — time travel
# Reads the bronze version saved before the merge of this run, and counts its rows against the current table.
print(f"Bronze version captured before this run's merge: {bronze_version}")
previous_bronze = spark.sql(f"SELECT * FROM {bronze_path} VERSION AS OF {bronze_version}")
print(f"Bronze rows before this run: {previous_bronze.count()}")
print(f"Bronze rows after this run: {spark.table(bronze_path).count()}")
previous_bronze.show(truncate=False)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative only: take the counts from your own run, and keep the placeholders.
# MAGIC
# MAGIC - `bronze_events`: 4 rows, the raw JSON string of each event.
# MAGIC - `silver_events`: 2 rows, the latest valid event of each customer.
# MAGIC - `gold_customer_totals`: 2 rows, one total per customer (`c1 = 110.0`, `c2 = 200.0`).
# MAGIC - Auto Loader checkpoint: `checkpointLocation` at `/Volumes/<catalog>/<schema>/playbook_files/autoloader/checkpoints/bronze_events`, a durable path for this stream alone.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example answer to the written step
# MAGIC
# MAGIC - `schemaLocation`: `/Volumes/<catalog>/<schema>/playbook_files/autoloader/schemas/bronze_events`
# MAGIC - `checkpointLocation`: `/Volumes/<catalog>/<schema>/playbook_files/autoloader/checkpoints/bronze_events`
# MAGIC - Privileges of the pipeline identity on the `playbook_files` Volume: `READ VOLUME`, `WRITE VOLUME`.
# MAGIC - Design only: Auto Loader is neither configured nor run in this lab.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Remove only the three assignment tables, if you own them and have saved the history you need: a dropped table loses its Delta history.
