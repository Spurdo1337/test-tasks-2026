-- Validation script for the PostgreSQL BoM explosion result.
-- Run this after bom_explosion_postgresql.sql has been executed.
-- Expected behavior:
--   - the annual FIN-root set in the source must match the result exactly;
--   - every source annual FIN root must appear in the final output;
--   - no extra FIN roots may appear in the final output;
--   - there must be no null keys in the final annual result.

\set ON_ERROR_STOP on

\echo ==== Validation: FIN root coverage ====

WITH source_fin_distinct AS (
    SELECT DISTINCT
        trim(plant_id) AS plant,
        year::int AS year,
        trim(produced_material) AS fin_material_id
    FROM public.bom_raw
    WHERE produced_material_release_type = 'FIN'
),
result_fin_distinct AS (
    SELECT DISTINCT
        trim(plant) AS plant,
        year::int AS year,
        trim(fin_material_id) AS fin_material_id
    FROM public.bom_explosion_yearly
),
missing AS (
    SELECT * FROM source_fin_distinct
    EXCEPT
    SELECT * FROM result_fin_distinct
),
extra AS (
    SELECT * FROM result_fin_distinct
    EXCEPT
    SELECT * FROM source_fin_distinct
),
counts AS (
    SELECT
        (SELECT COUNT(*) FROM source_fin_distinct) AS source_fin_roots_annual,
        (SELECT COUNT(*) FROM result_fin_distinct) AS result_fin_roots_annual,
        (SELECT COUNT(*) FROM missing) AS missing_cnt,
        (SELECT COUNT(*) FROM extra) AS extra_cnt,
        (SELECT COUNT(*)
         FROM public.bom_explosion_yearly
         WHERE plant IS NULL
            OR year IS NULL
            OR fin_material_id IS NULL
            OR prod_material_id IS NULL
            OR component_id IS NULL) AS null_key_cnt
)
SELECT * FROM counts;

DO $$
DECLARE
    source_fin_roots_annual bigint;
    result_fin_roots_annual bigint;
    missing_cnt bigint;
    extra_cnt bigint;
    null_key_cnt bigint;
BEGIN
    WITH source_fin_distinct AS (
        SELECT DISTINCT
            trim(plant_id) AS plant,
            year::int AS year,
            trim(produced_material) AS fin_material_id
        FROM public.bom_raw
        WHERE produced_material_release_type = 'FIN'
    ),
    result_fin_distinct AS (
        SELECT DISTINCT
            trim(plant) AS plant,
            year::int AS year,
            trim(fin_material_id) AS fin_material_id
        FROM public.bom_explosion_yearly
    ),
    missing AS (
        SELECT * FROM source_fin_distinct
        EXCEPT
        SELECT * FROM result_fin_distinct
    ),
    extra AS (
        SELECT * FROM result_fin_distinct
        EXCEPT
        SELECT * FROM source_fin_distinct
    )
    SELECT
        (SELECT COUNT(*) FROM source_fin_distinct),
        (SELECT COUNT(*) FROM result_fin_distinct),
        (SELECT COUNT(*) FROM missing),
        (SELECT COUNT(*) FROM extra)
    INTO source_fin_roots_annual, result_fin_roots_annual, missing_cnt, extra_cnt;

    SELECT COUNT(*)
    INTO null_key_cnt
    FROM public.bom_explosion_yearly
    WHERE plant IS NULL
       OR year IS NULL
       OR fin_material_id IS NULL
       OR prod_material_id IS NULL
       OR component_id IS NULL;

    RAISE NOTICE 'Source FIN roots (annual distinct): %', source_fin_roots_annual;
    RAISE NOTICE 'Result FIN roots (annual distinct): %', result_fin_roots_annual;
    RAISE NOTICE 'Missing roots: %', missing_cnt;
    RAISE NOTICE 'Extra roots: %', extra_cnt;
    RAISE NOTICE 'Null key rows: %', null_key_cnt;

    IF missing_cnt > 0 OR extra_cnt > 0 OR null_key_cnt > 0 OR source_fin_roots_annual <> result_fin_roots_annual THEN
        RAISE EXCEPTION
            'Validation failed: missing roots=%, extra roots=%, null keys=%, source annual roots=%, result annual roots=%',
            missing_cnt, extra_cnt, null_key_cnt, source_fin_roots_annual, result_fin_roots_annual;
    END IF;

    RAISE NOTICE 'Validation passed.';
END $$;
