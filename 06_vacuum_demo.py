# Databricks notebook source
# MAGIC %md
# MAGIC # 06 - VACUUM
# MAGIC Removes data files no longer referenced by the Delta log (e.g. after
# MAGIC compaction). `RETAIN 0 HOURS` is used here only so the effect is
# MAGIC visible immediately in a short lab session -- never do this on a real
# MAGIC table, it removes your ability to time-travel to older versions and
# MAGIC can break concurrent readers.

# COMMAND ----------

display(spark.sql("OPTIMIZE lakehouse.bronze.drivers"))

# COMMAND ----------

# MAGIC %md
# MAGIC **Serverless note:** `spark.databricks.delta.retentionDurationCheck.enabled`
# MAGIC cannot be overridden on serverless compute at all (Databricks blocks it
# MAGIC outright, unlike on a classic cluster). The supported workaround is to
# MAGIC set the retention as a **table property** instead, then call `VACUUM`
# MAGIC without an explicit `RETAIN` clause -- Delta uses the table property as
# MAGIC the effective retention, and the hardcoded 168-hour check only applies
# MAGIC to an explicit `RETAIN` value below that threshold.

# COMMAND ----------

spark.sql(
    "ALTER TABLE lakehouse.bronze.drivers "
    "SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = 'interval 0 hours')"
)
display(spark.sql("VACUUM lakehouse.bronze.drivers"))

# COMMAND ----------

# MAGIC %md
# MAGIC Safe, production-realistic call (default retention, 7 days):

# COMMAND ----------

spark.sql(
    "ALTER TABLE lakehouse.bronze.drivers "
    "SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = 'interval 168 hours')"
)
display(spark.sql("VACUUM lakehouse.bronze.drivers RETAIN 168 HOURS"))
