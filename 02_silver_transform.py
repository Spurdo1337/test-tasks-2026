# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Silver transform
# MAGIC Reads each Bronze Delta table as a stream (`trigger(availableNow=True)`),
# MAGIC cleans it, and writes to Silver. `drivers` and `vehicles` are upserted
# MAGIC by key (their attributes can change over time); `trips` are immutable
# MAGIC events, so they are simply appended.

# COMMAND ----------

from delta.tables import DeltaTable
from pyspark.sql import functions as F

CHECKPOINT_DIR = "/Volumes/lakehouse/bronze/landing/_checkpoints"

# COMMAND ----------


def upsert_silver(entity: str, key_col: str, source_table: str, target_table: str):
    def clean(df):
        return (
            df.filter(F.col(key_col).isNotNull())
            .withColumn("updated_ts", F.current_timestamp())
        )

    def merge_batch(microbatch_df, batch_id):
        clean_df = clean(microbatch_df).dropDuplicates([key_col])
        # Prefer isEmpty() over the RDD-based check: serverless compute does
        # not support the RDD API, and .isEmpty() is the modern equivalent.
        if clean_df.isEmpty():
            return
        spark_session = clean_df.sparkSession
        if spark_session.catalog.tableExists(target_table):
            target = DeltaTable.forName(spark_session, target_table)
            (
                target.alias("t")
                .merge(clean_df.alias("s"), f"t.{key_col} = s.{key_col}")
                .whenMatchedUpdateAll()
                .whenNotMatchedInsertAll()
                .execute()
            )
        else:
            clean_df.write.format("delta").saveAsTable(target_table)

    # ignoreChanges: OPTIMIZE on the Bronze source rewrites (removes+adds)
    # files without changing any actual row data. Delta's streaming source
    # can't tell that apart from a real delete by default and stops with
    # DELTA_SOURCE_IGNORE_DELETE. Since this notebook's own write is an
    # idempotent MERGE keyed on `key_col`, safely tolerating an occasional
    # re-read of already-seen rows here is harmless.
    stream = spark.readStream.option("ignoreChanges", "true").table(source_table)
    query = (
        stream.writeStream.foreachBatch(merge_batch)
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/silver_{entity}")
        .trigger(availableNow=True)
        .start()
    )
    query.awaitTermination()
    print(f"[silver_{entity}] batch complete")


# COMMAND ----------

upsert_silver("drivers", key_col="id", source_table="lakehouse.bronze.drivers", target_table="lakehouse.silver.drivers")

# COMMAND ----------

upsert_silver("vehicles", key_col="vehicle_id", source_table="lakehouse.bronze.vehicles", target_table="lakehouse.silver.vehicles")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Silver trips (append-only, no MERGE needed)

# COMMAND ----------

trips_stream = spark.readStream.table("lakehouse.bronze.trips")

cleaned_trips = (
    trips_stream.filter(F.col("trip_id").isNotNull() & F.col("driver_id").isNotNull())
    .filter(F.col("distance_km") >= 0)
    .withColumn("processed_ts", F.current_timestamp())
)

trips_query = (
    cleaned_trips.writeStream.format("delta")
    .option("checkpointLocation", f"{CHECKPOINT_DIR}/silver_trips")
    .trigger(availableNow=True)
    .toTable("lakehouse.silver.trips")
)
trips_query.awaitTermination()
print("[silver_trips] batch complete")
