# Databricks notebook source
# Assignment 08 - ETL Pipelines (medallion architecture).
# Simulates bronze -> silver -> gold on small JSON data, exercising Delta
# features: MERGE and time travel.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 08 — Medallion ETL
# MAGIC
# MAGIC Carry four sample events through bronze, silver and gold Delta tables, read an earlier table version, then design the state paths of a production stream.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Required: a scratch schema that already exists in Unity Catalog, where your identity can create, write and read tables.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Enter the scratch catalog and schema
# MAGIC
# MAGIC 1. Run **Create the catalog and schema widgets**.
# MAGIC 2. In the widget panel at the top of the notebook, type the real names of your scratch `catalog` and `schema`, without angle brackets.
# MAGIC 3. Run **Read and validate the widget values**; an error here means a widget is empty or malformed. With both values correct, run the cells below in order: they write tables into that schema.

# COMMAND ----------
# DBTITLE 1,Create the catalog and schema widgets
import re

# Creates the two empty text widgets that name the scratch schema of every table below.
dbutils.widgets.text("catalog", defaultValue="")
dbutils.widgets.text("schema", defaultValue="")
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
# MAGIC ## Step 2 — Land the raw events in bronze
# MAGIC
# MAGIC 1. Run **Exercise 1 — bronze: raw data as it lands**: it creates `<catalog>.<schema>.bronze_events` and fills it with the sample events.
# MAGIC 2. Read the printed `Bronze rows` count: 4 in an empty schema.
# MAGIC 3. In the `raw` column, confirm that each row still holds its original JSON string.
# MAGIC
# MAGIC Why the layers differ: LESSON.md, section "Why the three layers are different".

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
# MAGIC ## Step 3 — Clean and deduplicate the events in silver
# MAGIC
# MAGIC 1. Run **Exercise 2 — silver: clean, dedupe, type**: it rewrites `<catalog>.<schema>.silver_events` from bronze.
# MAGIC 2. In the cell, identify the rules: the type casts, the filter that drops invalid rows, the trim on the name, and the latest-event rule per `id`.
# MAGIC 3. From the output, explain why `e4` is excluded and which event wins for each customer.
# MAGIC 4. Note the `Silver rows` count (2) and the column types; compare both with bronze.
# MAGIC
# MAGIC Event by event: LESSON.md, section "Follow each event into the final result".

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
# MAGIC ## Step 4 — Upsert the customer totals in gold
# MAGIC
# MAGIC 1. Run **Exercise 3 — gold: MERGE into aggregate**: it upserts one total per customer into `<catalog>.<schema>.gold_customer_totals`.
# MAGIC 2. Confirm the aggregate: 2 rows, `c1 = 110.0` and `c2 = 200.0`.
# MAGIC 3. Note the logical table name and its row count.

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
# MAGIC ## Step 5 — Read bronze before the write
# MAGIC
# MAGIC 1. Run **Exercise 4 — time travel**: it prints the bronze version saved before this run's merge, then the row counts before and after it.
# MAGIC 2. Compare the counts: first run in an empty schema, 0 before and 4 after; rerun with the same events, 4 and 4.
# MAGIC 3. Note the printed version: it tells which snapshot was read. To query it yourself, write `VERSION AS OF <saved-version>` with that integer in place of the placeholder.
# MAGIC
# MAGIC Replays versus corrections: LESSON.md, section "Distinguish a replay from a correction".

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
# MAGIC ## Step 6 — Exercise 5: design the stream state paths
# MAGIC
# MAGIC Design only: nothing to run, and Auto Loader stays unconfigured.
# MAGIC
# MAGIC 1. Two separate durable paths, unique to this stream, under the topic 02 Volume `/Volumes/<catalog>/<schema>/playbook_files`: `schemaLocation` and `checkpointLocation`. Never a temporary local path.
# MAGIC 2. What to grant the pipeline identity on that Volume: `READ VOLUME` and `WRITE VOLUME`.
# MAGIC
# MAGIC **Your answer:**
# MAGIC
# MAGIC Write `<catalog>` and `<schema>`, not the real names. Recovery scenarios: LESSON.md, section "Design the transition to streaming".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a Markdown cell below this one and record:
# MAGIC
# MAGIC - The three logical table names: `bronze_events`, `silver_events` and `gold_customer_totals`.
# MAGIC - Their synthetic row counts: on a clean first run, 4, 2 and 2.
# MAGIC - One sentence giving the template of the Auto Loader checkpoint path.
# MAGIC
# MAGIC Leave your real catalog and schema names out of it: write `<catalog>` and `<schema>` instead.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the three tables until your evidence is saved. Then drop only `bronze_events`, `silver_events` and `gold_customer_totals`, and only if you own them and are authorized. A dropped table loses its Delta history.
# MAGIC
# MAGIC Keep the shared topic 02 Volume `playbook_files`: topic 10 uses it.
