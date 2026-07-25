# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Gold aggregation
# MAGIC
# MAGIC **Design note.** On serverless compute, `foreachBatch` only guarantees
# MAGIC *at-least-once* delivery (not exactly-once). An additive, streaming
# MAGIC "add this micro-batch's numbers to the running total" MERGE would risk
# MAGIC double-counting if a batch is ever retried. Instead, Gold here is a
# MAGIC plain **batch** recomputation from Silver every run: `CREATE OR REPLACE
# MAGIC TABLE ... AS SELECT ...`. Recomputing from scratch is idempotent by
# MAGIC construction, and at our data volumes it's cheap enough that there's no
# MAGIC real reason to optimise it into something incremental.

# COMMAND ----------

spark.sql(
    """
    CREATE OR REPLACE TABLE lakehouse.gold.driver_performance AS
    SELECT
        d.id AS driver_id,
        d.name,
        d.rating AS avg_rating,
        COUNT(t.trip_id) AS total_trips,
        COALESCE(SUM(t.distance_km), 0) AS total_distance_km,
        COALESCE(SUM(t.fare_amount), 0) AS total_revenue,
        current_timestamp() AS last_updated_ts
    FROM lakehouse.silver.drivers d
    LEFT JOIN lakehouse.silver.trips t ON t.driver_id = d.id
    GROUP BY d.id, d.name, d.rating
    """
)
print("[gold_driver_performance] recomputed")

# COMMAND ----------

spark.sql(
    """
    CREATE OR REPLACE TABLE lakehouse.gold.daily_trip_stats AS
    SELECT
        DATE(trip_ts) AS trip_date,
        COUNT(*) AS total_trips,
        COUNT(CASE WHEN status = 'completed' THEN 1 END) AS completed_trips,
        COUNT(CASE WHEN status = 'cancelled' THEN 1 END) AS cancelled_trips,
        SUM(fare_amount) AS total_revenue,
        SUM(distance_km) AS total_distance_km,
        current_timestamp() AS last_updated_ts
    FROM lakehouse.silver.trips
    GROUP BY DATE(trip_ts)
    """
)
print("[gold_daily_trip_stats] recomputed")

# COMMAND ----------

display(spark.sql("SELECT * FROM lakehouse.gold.driver_performance ORDER BY total_revenue DESC"))
