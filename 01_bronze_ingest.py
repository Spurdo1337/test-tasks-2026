# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Bronze ingestion (Auto Loader)
# MAGIC Ingests drivers / trips / vehicles from the landing Volume into Bronze
# MAGIC Delta tables using Auto Loader (`cloudFiles`).
# MAGIC
# MAGIC Serverless compute does not support time-based streaming triggers, so
# MAGIC every query below uses `trigger(availableNow=True)`: process everything
# MAGIC currently sitting in the landing Volume, then stop. The Job that runs
# MAGIC this notebook is scheduled to repeat every couple of minutes, which is
# MAGIC what gives us the "streaming" behaviour end to end.
# MAGIC
# MAGIC **Schema evolution note (drivers):** `cloudFiles.schemaEvolutionMode`
# MAGIC is set to `addNewColumns`. When a genuinely new column shows up in the
# MAGIC incoming files (e.g. `phone`), Auto Loader deliberately **fails this
# MAGIC run** with an `UnknownFieldException` after recording the new schema.
# MAGIC That is expected, not a bug -- give the Job task 1-2 retries, and the
# MAGIC *next* run picks up the evolved schema automatically and the Bronze
# MAGIC Delta table gains the new column. See the bottom of this notebook for
# MAGIC how to trigger that demo on purpose.

# COMMAND ----------

from pyspark.sql import functions as F

LANDING_ROOT = "/Volumes/lakehouse/bronze/landing"
DATA_DIR = f"{LANDING_ROOT}/data"
CHECKPOINT_DIR = f"{LANDING_ROOT}/_checkpoints"
SCHEMA_DIR = f"{LANDING_ROOT}/_schemas"

# COMMAND ----------


def ingest_bronze(entity: str, max_files_per_trigger: int = 50):
    stream = (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.inferColumnTypes", "true")
        .option("cloudFiles.schemaLocation", f"{SCHEMA_DIR}/{entity}")
        .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
        .option("cloudFiles.maxFilesPerTrigger", max_files_per_trigger)
        .load(f"{DATA_DIR}/{entity}")
    )

    enriched = stream.withColumn("ingest_ts", F.current_timestamp()).withColumn(
        "source_file", F.col("_metadata.file_path")
    )

    query = (
        enriched.writeStream.format("delta")
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/bronze_{entity}")
        .option("mergeSchema", "true")
        .trigger(availableNow=True)
        .toTable(f"lakehouse.bronze.{entity}")
    )
    query.awaitTermination()
    print(f"[bronze_{entity}] batch complete")


# COMMAND ----------

ingest_bronze("drivers")

# COMMAND ----------

ingest_bronze("trips")

# COMMAND ----------

ingest_bronze("vehicles")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Schema evolution demo (manual trigger)
# MAGIC 1. Run this cell to switch the generator to schema v2 (adds `phone`):
# MAGIC    ```python
# MAGIC    with open("/Volumes/lakehouse/bronze/landing/_control/drivers_schema_version.txt", "w") as f:
# MAGIC        f.write("2")
# MAGIC    ```
# MAGIC 2. Run `00_generate_data.py` once (or wait for its next scheduled run) so a
# MAGIC    file with `phone` lands in `data/drivers/`.
# MAGIC 3. Re-run the `ingest_bronze("drivers")` cell above. It will most likely
# MAGIC    **fail once** with `UnknownFieldException` -- that failure is Auto
# MAGIC    Loader recording the new schema. Run the same cell again (or let the
# MAGIC    Job's automatic retry do it) and it will succeed, with `phone` now
# MAGIC    part of `lakehouse.bronze.drivers`.
