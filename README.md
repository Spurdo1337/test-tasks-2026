# Databricks Lakehouse Lab

Bronze/Silver/Gold medallion pipeline for a simulated drivers/trips/vehicles
feed, running on a real Databricks serverless. Ingestion via
Auto Loader, orchestration via a scheduled Databricks Job, plus standalone
demo notebooks for Delta Lake's advanced features (schema evolution, time
travel, OPTIMIZE/Z-ORDER, Liquid Clustering, VACUUM, join strategies) and
Unity Catalog access control.

## Notebooks

| # | Notebook | Type | Role |
|---|---|---|---|
| 00 | `generate_data` | Job task | Faker producer, writes one small batch per run |
| 01 | `bronze_ingest` | Job task | Auto Loader: landing -> `bronze.{drivers,trips,vehicles}` |
| 02 | `silver_transform` | Job task | Clean + upsert/append -> `silver.{drivers,trips,vehicles}` |
| 03 | `gold_aggregate` | Job task | Batch recompute -> `gold.{driver_performance,daily_trip_stats}` |
| 04 | `time_travel_demo` | Manual | `DESCRIBE HISTORY`, `VERSION AS OF`, `RESTORE` |
| 05 | `optimize_zorder_clustering` | Manual | Compaction, `ZORDER BY`, Liquid Clustering |
| 06 | `vacuum_demo` | Manual | `VACUUM`, retention via table properties |
| 07 | `join_strategies_demo` | Manual | Broadcast vs. shuffle join plans (`.explain()`) |
| 08 | `security_grants` | Manual | `GRANT`/`REVOKE` on `gold` for a second user |
| 09 | `sql_development` | Manual | 2 DDL, 2 DML, 2 DQL |

## One-time setup (per Databricks trial account)

Run once, in SQL Editor on the Serverless Starter Warehouse:

```sql
CREATE CATALOG IF NOT EXISTS lakehouse;
USE CATALOG lakehouse;
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

CREATE VOLUME IF NOT EXISTS lakehouse.bronze.landing;
```

Then, in **Settings -> Identity and access -> Users -> Add user**, invite a
second workspace user (any second email you control). This user is the
target of the `GRANT`/`REVOKE` demo in notebook 08 — update the
`SECOND_USER` variable at the top of that notebook to match whichever email
is *not* the account owner running these notebooks.

Import all 10 `.py` files (Workspace -> your folder -> Import -> File,
multi-select) into a folder, e.g. `lakehouse_lab`.

## Running the pipeline (Job, scheduled)

Create a Job (**Workflows -> Create Job**) with 4 tasks, each on **Serverless**
compute, each with a **10-minute timeout** and **1-2 retries**:

```
generate_data -> bronze_ingest -> silver_transform -> gold_aggregate
```

(`Depends on` chains them in that order.)

Add a schedule trigger (**Schedules & Triggers**) at **15-20 minute**
intervals — not shorter. Serverless bills per cold start, and if the
interval is shorter than one full run (cold start + all 4 tasks), runs
queue back-to-back with no idle gap between them, which burns budget fast.
Check **Runs -> List** after a few runs and set the interval comfortably
above the observed `Duration`.

**Only keep the trigger on while actively working.** Pause it
(**Schedules & Triggers -> Pause**, or delete the trigger) as soon as
you've collected enough runs for whatever you're about to test, and verify
under **Runs -> Active** that nothing is left running or queued.

Notebooks 04-09 are **not** part of the Job — run them manually, on demand,
with the Job paused (they read/write the same tables the Job writes to;
running them concurrently invites `ConcurrentAppendException` and, for 04,
undermines the point of the demo since `RESTORE` changes table state the Job
would otherwise be appending to).

## How many Job runs you actually need

| Goal | Runs needed | Why |
|---|---|---|
| Confirm the pipeline works at all | 1 | Just check nothing throws and tables get rows |
| `time_travel_demo` has real history to show | 3-5 | Each `bronze_ingest` run is a new Delta version |
| `RESTORE` has an older version to roll back to | 2+ | Need at least one version distinct from current |
| `optimize_zorder_clustering` has small files to compact | 3-5 | Each run's micro-batch writes its own small file(s) |

4-5 runs is generally enough for all of the above; more is just extra spend
with no added value for these demos.

## Restarting from a clean state

If you need to wipe and start over (e.g. after a schema/type bug fix that
requires re-ingesting from scratch):

```sql
DROP TABLE IF EXISTS lakehouse.bronze.drivers;
DROP TABLE IF EXISTS lakehouse.bronze.trips;
DROP TABLE IF EXISTS lakehouse.bronze.vehicles;
DROP TABLE IF EXISTS lakehouse.silver.drivers;
DROP TABLE IF EXISTS lakehouse.silver.trips;
DROP TABLE IF EXISTS lakehouse.silver.vehicles;
DROP TABLE IF EXISTS lakehouse.gold.driver_performance;
DROP TABLE IF EXISTS lakehouse.gold.daily_trip_stats;
```

```python
dbutils.fs.rm("/Volumes/lakehouse/bronze/landing/_schemas", recurse=True)
dbutils.fs.rm("/Volumes/lakehouse/bronze/landing/_checkpoints", recurse=True)
```

Dropping tables alone is not enough — Auto Loader's schema/checkpoint state
under `_schemas` / `_checkpoints` also has to go, or it will keep enforcing
whatever schema/offsets it inferred on the previous run.

Landing files themselves (`/Volumes/lakehouse/bronze/landing/data/...`) do
not need to be deleted — Auto Loader with a fresh checkpoint will happily
reprocess them as if they were new.

## Schema evolution demo (`drivers` gains `phone`)

Requires the Job to be **paused** first (it auto-restarts any task that
exits, including `bronze_ingest` run with the old schema, which would just
undo the switch):

1. Pause the Job trigger, confirm `Runs -> Active` is empty.
2. Switch the generator to schema v2:
   ```python
   dbutils.fs.put(
       "/Volumes/lakehouse/bronze/landing/_control/drivers_schema_version.txt",
       "2", overwrite=True
   )
   ```
3. Run `00_generate_data` once manually so a file with `phone` lands.
4. Run `01_bronze_ingest`'s `ingest_bronze("drivers")` cell. It will very
   likely **fail once** with `UnknownFieldException` -- that failure is Auto
   Loader recording the new schema, not a real error. Run the same cell
   again and it succeeds, with `phone` now part of `lakehouse.bronze.drivers`
   (old rows show `NULL` for it).
5. Resume the Job trigger to go back to scheduled runs.

## Testing / validating each notebook

**00/01/02/03 (Job tasks):** after a few runs, confirm data flowed through
every layer:
```sql
SELECT COUNT(*) FROM lakehouse.bronze.drivers;
SELECT COUNT(*) FROM lakehouse.bronze.trips;
SELECT COUNT(*) FROM lakehouse.bronze.vehicles;
SELECT COUNT(*) FROM lakehouse.silver.drivers;
SELECT COUNT(*) FROM lakehouse.silver.trips;
SELECT COUNT(*) FROM lakehouse.silver.vehicles;
SELECT COUNT(*) FROM lakehouse.gold.driver_performance;
SELECT COUNT(*) FROM lakehouse.gold.daily_trip_stats;
```
All should be non-zero and growing across runs. Also sanity-check for
Auto Loader's rescued-data column (should be empty; a non-zero count means
some incoming records don't match the expected shape):
```sql
SELECT COUNT(*) FROM lakehouse.bronze.trips WHERE _rescued_data IS NOT NULL;
```

**04 (time travel):** `DESCRIBE HISTORY` should list one row per
`bronze_ingest` run plus one extra `RESTORE` row after the notebook runs.
Row count in `bronze.drivers` should visibly change after `RESTORE`.

**05 (optimize/Z-ORDER/clustering):** `display()` output is a table with a
`metrics` column holding a nested JSON summary — click the `>` arrow on the
row to expand it. Look for `numFilesRemoved` > 1 and `numFilesAdded` = 1 as
evidence real compaction happened (0/0 means there was nothing to compact,
e.g. an empty table or already-compacted data — not itself an error, but
worth checking the source table actually has rows first).

**06 (VACUUM):** same nested-JSON `display()` format. A `VACUUM` on a table
with no removable files returns an empty/near-empty result — check
`DESCRIBE DETAIL <table>` for `numFiles > 0` first if the output looks
suspiciously empty.

**07 (join strategies):** not a timing benchmark — it prints two physical
plans. Confirm the first `.explain()` output contains `BroadcastHashJoin`
and the second contains `SortMergeJoin`. That's the entire test; there's no
numeric result to check.

**08 (security):** after granting, verify from the *owner* session:
```sql
SHOW GRANTS `<second_user_email>` ON SCHEMA lakehouse.gold;
```
Then, logged in as the second user (accept their invite email first, open
the workspace in a separate/incognito browser session):
```sql
SELECT * FROM lakehouse.gold.driver_performance LIMIT 5;  -- should succeed
DELETE FROM lakehouse.gold.driver_performance WHERE 1=1;  -- should be denied
```

**09 (SQL development):** run all cells top to bottom; each `display()`
should return a populated table with no exceptions. The `ADD COLUMN` cell
is safe to re-run (wrapped in `try/except` since Databricks SQL has no
`ADD COLUMN IF NOT EXISTS`).

## Screenshots

![Tasks](./screenshots/jobs_and_pipelines_tasks.PNG)
![Runs](./screenshots/jobs_and_pipelines_runs.PNG)
