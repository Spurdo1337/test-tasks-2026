# Databricks notebook source
# MAGIC %md
# MAGIC # 07 - Broadcast Join vs Shuffle Join

# COMMAND ----------

from pyspark.sql.functions import broadcast

trips = spark.table("lakehouse.silver.trips")
drivers = spark.table("lakehouse.silver.drivers")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Broadcast join
# MAGIC `silver.drivers` is small (a few dozen rows) -- copying it to every
# MAGIC executor and joining locally avoids a network shuffle entirely.

# COMMAND ----------

broadcast_join = trips.join(broadcast(drivers), trips.driver_id == drivers.id)
broadcast_join.explain()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Same join, forced into a shuffle (sort-merge) join

# COMMAND ----------

# MAGIC %md
# MAGIC ## Same join, forced into a shuffle (sort-merge) join
# MAGIC **Serverless note:** `spark.sql.autoBroadcastJoinThreshold` cannot be
# MAGIC overridden on serverless compute (same restriction as the VACUUM
# MAGIC retention config). The supported way to force a specific join strategy
# MAGIC here is an explicit **join hint** in the query itself, which works
# MAGIC regardless of config lockdowns.

# COMMAND ----------

shuffle_join = trips.join(drivers.hint("merge"), trips.driver_id == drivers.id)
shuffle_join.explain()
