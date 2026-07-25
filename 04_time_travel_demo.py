# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Time Travel & Recovery
# MAGIC Run this after `01_bronze_ingest.py` has produced at least a couple of
# MAGIC versions of `lakehouse.bronze.drivers` (run it a few times, a few
# MAGIC minutes apart, so there's real history to look at).

# COMMAND ----------

TABLE = "lakehouse.bronze.drivers"

history = spark.sql(f"DESCRIBE HISTORY {TABLE}")
display(history.select("version", "timestamp", "operation"))

# COMMAND ----------

print("== Row count at each version (oldest first) ==")
versions_desc = [row["version"] for row in history.select("version").collect()]
versions_asc = list(reversed(versions_desc))
counts_by_version = {}
for v in versions_asc:
    cnt = spark.sql(f"SELECT COUNT(*) AS c FROM {TABLE} VERSION AS OF {v}").collect()[0]["c"]
    counts_by_version[v] = cnt
    print(f"  version {v}: {cnt} rows")

# Pick the oldest version that actually has data -- some early versions in
# this lab's history can be legitimately empty (e.g. a stuck-checkpoint
# micro-batch that committed 0 rows during earlier debugging). Blindly
# restoring to the true oldest version could just take you back to that
# empty state, which isn't a meaningful time-travel demo.
non_empty_versions = [v for v, c in counts_by_version.items() if c > 0]
if not non_empty_versions:
    raise RuntimeError(
        "No version of this table has any rows. Re-run bronze_ingest to "
        "populate it before running this demo."
    )
oldest_version = non_empty_versions[0]
print(f"\nUsing version {oldest_version} as the 'past' state for this demo "
      f"({counts_by_version[oldest_version]} rows).")

print(f"== Reading {TABLE} VERSION AS OF {oldest_version} (a past state) ==")
display(spark.sql(f"SELECT * FROM {TABLE} VERSION AS OF {oldest_version} LIMIT 20"))

# COMMAND ----------

# MAGIC %md
# MAGIC `TIMESTAMP AS OF` reference syntax (all our data was generated today,
# MAGIC so a real "yesterday" timestamp has no rows yet -- this is what you'd
# MAGIC run against a table that has existed for more than a day):
# MAGIC ```sql
# MAGIC SELECT * FROM lakehouse.bronze.drivers TIMESTAMP AS OF '2026-07-15 00:00:00'
# MAGIC ```

# COMMAND ----------

spark.sql(f"RESTORE TABLE {TABLE} TO VERSION AS OF {oldest_version}")
print("Restored. Row count is now:")
display(spark.sql(f"SELECT COUNT(*) AS row_count FROM {TABLE}"))

# COMMAND ----------

# MAGIC %md
# MAGIC `RESTORE` is itself a new transaction -- it doesn't erase history, it
# MAGIC appends to it. Confirm below: a new row with `operation = RESTORE`.
# MAGIC
# MAGIC **Important caveat:** `RESTORE` only rewinds this Delta table. It does
# MAGIC **not** rewind the upstream Auto Loader checkpoint that fed it. If rows
# MAGIC restored away here came from files the checkpoint has already marked
# MAGIC as processed, simply re-running Bronze ingestion will **not** bring
# MAGIC them back -- Auto Loader will skip those files again, since as far as
# MAGIC it's concerned it already delivered them once. Recovering that data
# MAGIC would require resetting the checkpoint itself (see README's "Restarting
# MAGIC from a clean state"), which reprocesses the entire landing zone from
# MAGIC scratch.

# COMMAND ----------

display(spark.sql(f"DESCRIBE HISTORY {TABLE}").select("version", "timestamp", "operation"))
