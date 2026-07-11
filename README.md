# Snowflake DWH + Airflow + BI

This project demonstrates a small Snowflake-based data warehouse for airline passenger data, orchestrated by Airflow and deployed with Docker Compose.

## Layers

- Bronze: raw landing table loaded from a Snowflake internal stage.
- Silver: cleaned and deduplicated staging table.
- Gold: dimensional model with fact and dimension tables.
- Audit: procedure-level load logging.
- Security: secure view protected by a row access policy.

## Project structure

- `dags/airline_bootstrap_dag.py` - creates Snowflake objects and stored procedures.
- `dags/airline_pipeline_dag.py` - uploads data and runs the ETL pipeline.
- `dags/snowflake_sql.py` - all SQL/DDL/procedure definitions used by both DAGs.
- `data/airline_dataset.csv` - source file for the demo.
- `sql/manual/time_travel_examples.sql` - sample Snowflake Time Travel statements (run manually in a worksheet, not part of any DAG).
- `PowerBI_screenshots/flights_by_country.pbix` - Power BI report file (flight count by country, built on the Gold star schema).
- `PowerBI_screenshots/flights_by_country.PNG` - screenshot of the report.
- `docker-compose.yml` - Airflow stack.
- `Dockerfile` - custom Airflow image with Snowflake libraries.

## How to run

1. Create a Snowflake trial account.
2. Copy `.env.example` to `.env` and fill in your Snowflake credentials.
3. Start the stack:

```bash
docker compose up --build -d
```

4. Open Airflow and run the DAGs in this order:
   - `snowflake_bootstrap`
   - `airline_dwh_pipeline`

## Environment variables

The pipeline uses these values from `.env`:

- `SNOWFLAKE_ACCOUNT`
- `SNOWFLAKE_USER`
- `SNOWFLAKE_PASSWORD`
- `SNOWFLAKE_ROLE`
- `SNOWFLAKE_WAREHOUSE`
- `SNOWFLAKE_DATABASE`
- `AIRFLOW_UID`
- `AIRFLOW_ADMIN_USERNAME`
- `AIRFLOW_ADMIN_PASSWORD`
- `AIRFLOW_ADMIN_EMAIL`

## What the DAGs do

### `snowflake_bootstrap`
Creates the database, schemas, warehouse, stage, file format, tables, streams, stored procedures, audit log table, row access policy, and secure view.

### `airline_dwh_pipeline`
Uploads the CSV file to the internal stage, runs the bronze load procedure, then runs the silver and gold transformation procedures, and finally validates the result: it fails the task (and the DAG run) if Bronze/Silver/Gold/dimension tables are empty, if `GOLD.FACT_FLIGHTS` row count doesn't match `SILVER.STG_FLIGHTS`, or if any row in `GOLD.FACT_FLIGHTS` has a NULL foreign key.

## Validation queries

After the pipeline finishes, run:

```sql
SELECT COUNT(*) FROM AIRLINE_DWH.BRONZE.RAW_FLIGHTS;
SELECT COUNT(*) FROM AIRLINE_DWH.SILVER.STG_FLIGHTS;
SELECT COUNT(*) FROM AIRLINE_DWH.GOLD.FACT_FLIGHTS;
SELECT * FROM AIRLINE_DWH.AUDIT.ETL_AUDIT_LOG ORDER BY EXECUTED_AT DESC;
SELECT * FROM AIRLINE_DWH.ANALYTICS.SECURE_FACT_FLIGHTS_V LIMIT 20;
```

Re-running `airline_dwh_pipeline` with the same source file should report
`LOAD_SKIPPED` for the bronze load step, with row counts above staying the same.

## Testing row-level security

By default you connect as `ACCOUNTADMIN` (see `.env.example`), and the
policy always lets `ACCOUNTADMIN` see every row — so nothing looks
filtered. To see the policy actually filter rows, run this in a Snowflake
worksheet after the pipeline has loaded data:

```sql
USE ROLE PUBLIC;
USE WAREHOUSE AIRLINE_DWH_WH;
SELECT COUNTRY_NAME, COUNT(*)
FROM AIRLINE_DWH.ANALYTICS.SECURE_FACT_FLIGHTS_V
GROUP BY COUNTRY_NAME
ORDER BY COUNTRY_NAME;
```

You should only see `United States`, `Canada`, and `United Kingdom` (the
countries listed for `PUBLIC` in `SECURITY.ALLOWED_COUNTRY_ROLES`). Switch
back with `USE ROLE ACCOUNTADMIN;` to see every country again.

## BI reporting

Power BI Desktop is connected directly to Snowflake with the native Snowflake connector (Get Data → Database → Snowflake), reading straight from the Gold star schema rather than through the secure view, so Power BI resolves the fact/dimension relationships itself.

Connection settings used:
- **Server**: `<account_locator>.snowflakecomputing.com` - use the full account identifier from `SNOWFLAKE_ACCOUNT` (including the organization prefix, e.g. `ORG-ACCOUNT.snowflakecomputing.com`), not just the account name.
- **Warehouse**: `AIRLINE_DWH_WH`
- **Role** (Advanced options): `ACCOUNTADMIN`
- **Authentication**: Database (username/password from `.env`)
- **Data connectivity mode**: Import

Tables imported: `GOLD.FACT_FLIGHTS`, `GOLD.DIM_PASSENGER`, `GOLD.DIM_AIRPORT`, `GOLD.DIM_PILOT`, `GOLD.DIM_DATE`. Relationships between them are built (or auto-detected) on the `*_SK` surrogate keys, reproducing the star schema in Power BI's Model view.

Report: `PowerBI_screenshots/flights_by_country.pbix` - a bar chart of flight count by country (`DIM_AIRPORT.COUNTRY_NAME` vs. count of `FACT_FLIGHTS` rows). Screenshot: `PowerBI_screenshots/flights_by_country.PNG`.

## Notes

- The secure view is built on `GOLD.FACT_FLIGHTS`.
- The row access policy filters rows by country, using `SECURITY.ALLOWED_COUNTRY_ROLES` as a role → allowed-country mapping table.
- `time_travel_examples.sql` contains two DDL and two DML examples that use Snowflake Time Travel. It is self-contained: it captures its own "before" timestamps and makes its own changes, so it works regardless of when you run it.
