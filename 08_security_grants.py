# Databricks notebook source
# MAGIC %md
# MAGIC # 08 - Security & Administration
# MAGIC
# MAGIC The assignment asks to create a user `innowise@innowise.com` and a
# MAGIC group `innowise`. Two adjustments were made for this real trial:
# MAGIC - `innowise.com` isn't a domain we control, so a real personal email
# MAGIC   was used instead as the second workspace user.
# MAGIC - Creating an **account-level group** requires Account Console access,
# MAGIC   which isn't available on this trial (workspace-level groups exist,
# MAGIC   but Unity Catalog privileges only recognise account-level
# MAGIC   groups). So access control below targets that user directly, which
# MAGIC   demonstrates the exact same READ-allow / WRITE-deny mechanics.
# MAGIC
# MAGIC These GRANT/REVOKE statements were already run once when the workspace
# MAGIC was set up; re-running them here is safe (idempotent) and documents
# MAGIC them alongside the rest of the pipeline.

# COMMAND ----------

# MAGIC %md
# MAGIC **Correction:** modern Unity Catalog's privilege model only has
# MAGIC `GRANT` and `REVOKE` -- there is no `DENY` command (that existed only
# MAGIC in the older, legacy Hive Metastore Table ACL model on classic
# MAGIC clusters, not in Unity Catalog). Practically this doesn't change the
# MAGIC outcome: privileges are opt-in in Unity Catalog, so simply never
# MAGIC granting MODIFY/INSERT/UPDATE/DELETE already means the user has no
# MAGIC write access. `REVOKE` below is added defensively -- it's a safe,
# MAGIC idempotent no-op if the privilege was never granted in the first
# MAGIC place, but explicitly documents the intent.

# COMMAND ----------

SECOND_USER = "spurdogpt@gmail.com"

spark.sql(f"GRANT USE CATALOG ON CATALOG lakehouse TO `{SECOND_USER}`")
spark.sql(f"GRANT USE SCHEMA ON SCHEMA lakehouse.gold TO `{SECOND_USER}`")
spark.sql(f"GRANT SELECT ON SCHEMA lakehouse.gold TO `{SECOND_USER}`")
spark.sql(f"REVOKE MODIFY ON SCHEMA lakehouse.gold FROM `{SECOND_USER}`")

print(f"Granted READ, ensured no WRITE (MODIFY) on lakehouse.gold for {SECOND_USER}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verify
# MAGIC Run as the workspace owner (this notebook's identity) -- shows what
# MAGIC permissions are currently in effect for the second user.

# COMMAND ----------

display(spark.sql(f"SHOW GRANTS `{SECOND_USER}` ON SCHEMA lakehouse.gold"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Live proof (do this manually)
# MAGIC Log into the workspace as `spurdogpt@gmail.com` (accept the invite
# MAGIC email first) and, in a SQL Editor query attached to any serverless
# MAGIC warehouse, run:
# MAGIC ```sql
# MAGIC SELECT * FROM lakehouse.gold.driver_performance LIMIT 5;   -- should succeed
# MAGIC DELETE FROM lakehouse.gold.driver_performance WHERE total_trips = 0;  -- should be denied
# MAGIC ```
