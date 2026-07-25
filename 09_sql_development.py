# Databricks notebook source
# MAGIC %md
# MAGIC # 09 - SQL Development
# MAGIC Run after `03_gold_aggregate.py` has produced data in `lakehouse.gold`.

# COMMAND ----------

# MAGIC %md
# MAGIC ## DDL 1 -- CTAS: derive a table of top-rated drivers

# COMMAND ----------

spark.sql(
    """
    CREATE TABLE IF NOT EXISTS lakehouse.gold.top_rated_drivers
    USING DELTA AS
    SELECT driver_id, name, avg_rating, total_trips, total_revenue
    FROM lakehouse.gold.driver_performance
    WHERE avg_rating >= 4.0
    """
)
display(spark.table("lakehouse.gold.top_rated_drivers"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## DDL 2 -- manual schema change: ADD COLUMN

# COMMAND ----------

try:
    spark.sql("ALTER TABLE lakehouse.bronze.drivers ADD COLUMN loyalty_tier STRING")
except Exception as e:
    print(f"Column probably already exists, skipping: {e}")
display(spark.sql("DESCRIBE lakehouse.bronze.drivers"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## DML 1 -- UPDATE

# COMMAND ----------

spark.sql(
    """
    UPDATE lakehouse.gold.driver_performance
    SET avg_rating = 5.0
    WHERE driver_id = (SELECT driver_id FROM lakehouse.gold.driver_performance LIMIT 1)
    """
)
display(spark.sql("SELECT * FROM lakehouse.gold.driver_performance ORDER BY avg_rating DESC LIMIT 5"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## DML 2 -- DELETE

# COMMAND ----------

spark.sql("DELETE FROM lakehouse.gold.driver_performance WHERE total_trips = 0")
display(spark.sql("SELECT COUNT(*) AS remaining_rows FROM lakehouse.gold.driver_performance"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## DQL 1 -- window function: rank drivers by revenue

# COMMAND ----------

display(
    spark.sql(
        """
        SELECT
            driver_id,
            name,
            total_revenue,
            RANK() OVER (ORDER BY total_revenue DESC) AS revenue_rank
        FROM lakehouse.gold.driver_performance
        """
    )
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## DQL 2 -- join Gold with Silver: each driver's currently assigned vehicle

# COMMAND ----------

display(
    spark.sql(
        """
        SELECT
            gp.driver_id,
            gp.name,
            gp.total_trips,
            v.make,
            v.model,
            v.plate_number
        FROM lakehouse.gold.driver_performance gp
        JOIN lakehouse.silver.vehicles v ON v.driver_id = gp.driver_id
        ORDER BY gp.total_trips DESC
        """
    )
)
