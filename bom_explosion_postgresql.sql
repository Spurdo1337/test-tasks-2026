-- PostgreSQL script for BoM explosion
-- This script is meant to be launched from the project folder through run_postgresql.cmd.
--
-- It:
--   1) creates the target database if it does not exist;
--   2) connects to it;
--   3) creates the raw table;
--   4) loads task_2_data_ex.csv from the same folder;
--   5) builds the clean, monthly, and yearly explosion views.

\set ON_ERROR_STOP on

\echo ==== Step 1/5: create database if needed ====
SELECT format('CREATE DATABASE %I', :'db_name')
WHERE NOT EXISTS (
    SELECT 1
    FROM pg_database
    WHERE datname = :'db_name'
)\gexec

\echo ==== Step 2/5: connect to target database ====
\connect :db_name

DROP VIEW IF EXISTS public.bom_explosion_yearly CASCADE;
DROP VIEW IF EXISTS public.bom_explosion_monthly CASCADE;
DROP VIEW IF EXISTS public.bom_clean CASCADE;
DROP TABLE IF EXISTS public.bom_raw;

CREATE TABLE public.bom_raw (
    year                               integer,
    month                              integer,
    produced_material                  text,
    produced_material_production_type   text,
    produced_material_release_type      text,
    produced_material_quantity         text,
    component_material                 text,
    component_material_production_type text,
    component_material_release_type    text,
    component_material_quantity        text,
    plant_id                           text
);

\echo ==== Step 3/5: load source CSV ====
\copy public.bom_raw
FROM :'csv_path'
WITH (FORMAT csv, HEADER true, DELIMITER ',', QUOTE '"');

CREATE INDEX IF NOT EXISTS ix_bom_raw_lookup
    ON public.bom_raw (plant_id, year, month, produced_material);

\echo ==== Step 4/5: build clean and explosion views ====

CREATE OR REPLACE VIEW public.bom_clean AS
SELECT
    year::int AS year,
    month::int AS month,
    trim(plant_id) AS plant,
    trim(produced_material) AS material_id,
    trim(produced_material_production_type) AS material_production_type,
    trim(produced_material_release_type) AS material_release_type,
    nullif(replace(produced_material_quantity, ',', ''), '')::numeric AS material_production_quantity,
    trim(component_material) AS component_id,
    trim(component_material_production_type) AS component_material_production_type,
    trim(component_material_release_type) AS component_material_release_type,
    nullif(replace(component_material_quantity, ',', ''), '')::numeric AS component_consumption_quantity
FROM public.bom_raw
WHERE year IS NOT NULL
  AND month IS NOT NULL
  AND plant_id IS NOT NULL
  AND produced_material IS NOT NULL
  AND component_material IS NOT NULL;

CREATE OR REPLACE VIEW public.bom_explosion_monthly AS
WITH RECURSIVE roots AS (
    SELECT
        c.year,
        c.month,
        c.plant,
        c.material_id AS fin_material_id,
        c.material_release_type AS fin_material_release_type,
        c.material_production_type AS fin_material_production_type,
        c.material_production_quantity AS fin_production_quantity,
        c.component_id AS start_component_id
    FROM public.bom_clean c
    WHERE c.material_release_type = 'FIN'
),
explosion AS (
    SELECT
        r.year,
        r.month,
        r.plant,
        r.fin_material_id,
        r.fin_material_release_type,
        r.fin_material_production_type,
        r.fin_production_quantity,
        c.material_id AS prod_material_id,
        c.material_release_type AS prod_material_release_type,
        c.material_production_type AS prod_material_production_type,
        c.material_production_quantity AS prod_material_production_quantity,
        c.component_id,
        c.component_material_release_type,
        c.component_material_production_type,
        c.component_consumption_quantity,
        ARRAY[(c.material_id || '|' || c.component_id)]::text[] AS path
    FROM roots r
    JOIN public.bom_clean c
      ON c.plant = r.plant
     AND c.year = r.year
     AND c.month = r.month
     AND c.material_id = r.start_component_id

    UNION ALL

    SELECT
        e.year,
        e.month,
        e.plant,
        e.fin_material_id,
        e.fin_material_release_type,
        e.fin_material_production_type,
        e.fin_production_quantity,
        c.material_id AS prod_material_id,
        c.material_release_type AS prod_material_release_type,
        c.material_production_type AS prod_material_production_type,
        c.material_production_quantity AS prod_material_production_quantity,
        c.component_id,
        c.component_material_release_type,
        c.component_material_production_type,
        c.component_consumption_quantity,
        e.path || (c.material_id || '|' || c.component_id)
    FROM explosion e
    JOIN public.bom_clean c
      ON c.plant = e.plant
     AND c.year = e.year
     AND c.month = e.month
     AND c.material_id = e.component_id
    WHERE e.component_material_release_type = 'PROD'
      AND NOT ((c.material_id || '|' || c.component_id) = ANY (e.path))
)
SELECT
    plant,
    year,
    fin_material_id,
    fin_material_release_type,
    fin_material_production_type,
    fin_production_quantity,
    prod_material_id,
    prod_material_release_type,
    prod_material_production_type,
    prod_material_production_quantity,
    component_id,
    component_material_release_type,
    component_material_production_type,
    component_consumption_quantity
FROM explosion;

CREATE OR REPLACE VIEW public.bom_explosion_yearly AS
SELECT
    plant,
    fin_material_id,
    fin_material_release_type,
    fin_material_production_type,
    SUM(fin_production_quantity) AS fin_production_quantity,
    prod_material_id,
    prod_material_release_type,
    prod_material_production_type,
    SUM(prod_material_production_quantity) AS prod_material_production_quantity,
    component_id,
    component_material_release_type,
    component_material_production_type,
    SUM(component_consumption_quantity) AS component_consumption_quantity,
    year
FROM public.bom_explosion_monthly
GROUP BY
    plant,
    year,
    fin_material_id,
    fin_material_release_type,
    fin_material_production_type,
    prod_material_id,
    prod_material_release_type,
    prod_material_production_type,
    component_id,
    component_material_release_type,
    component_material_production_type
ORDER BY
    plant,
    year,
    fin_material_id,
    prod_material_id,
    component_id;

\echo ==== Step 5/5: done ====
