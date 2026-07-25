# Databricks notebook source
# MAGIC %md
# MAGIC # 05 - Optimization: compaction, Z-ORDER, Liquid Clustering

# COMMAND ----------

# MAGIC %md
# MAGIC ## Small-file compaction + Z-ORDER on `bronze.drivers`
# MAGIC `rating` is a high-cardinality column that's a natural filter/sort
# MAGIC target -- a good Z-ORDER candidate.

# COMMAND ----------

display(spark.sql("OPTIMIZE lakehouse.bronze.drivers ZORDER BY (rating)"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Liquid Clustering on `silver.trips`
# MAGIC Clustered by `driver_id`, since most of our queries filter/join on it.

# COMMAND ----------

spark.sql("ALTER TABLE lakehouse.silver.trips CLUSTER BY (driver_id)")
display(spark.sql("OPTIMIZE lakehouse.silver.trips"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## File layout before/after

# COMMAND ----------

display(spark.sql("DESCRIBE DETAIL lakehouse.bronze.drivers").select("numFiles", "sizeInBytes"))
display(spark.sql("DESCRIBE DETAIL lakehouse.silver.trips").select("numFiles", "sizeInBytes"))
