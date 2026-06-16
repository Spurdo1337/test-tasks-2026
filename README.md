# BoM Explosion Package

This package contains a Pandas notebook and a PostgreSQL solution for exploding the BoM hierarchy by `plant`, `year`, and `month`, and then aggregating the result to annual level.

The project is portable: all file paths are relative to the project folder, and no user-specific paths are hardcoded.

## Files

- `task_2_data_ex.xlsx` — source workbook
- `task_2_data_ex.csv` — CSV copy used by PostgreSQL
- `bom_explosion_pandas_notebook.ipynb` — Pandas implementation
- `bom_explosion_postgresql.sql` — one-command PostgreSQL build script
- `validate_bom_postgresql.sql` — standalone SQL validation script
- `run_notebook.cmd` — Windows launcher for the notebook
- `run_postgresql.cmd` — Windows launcher for the PostgreSQL pipeline
- `run_validation.cmd` — Windows launcher for the SQL validation
- `requirements.txt` — Python dependencies

## Data shape

The source data is a flat BoM table with these columns:

- `year`
- `month`
- `produced_material`
- `produced_material_production_type`
- `produced_material_release_type`
- `produced_material_quantity`
- `component_material`
- `component_material_production_type`
- `component_material_release_type`
- `component_material_quantity`
- `plant_id`

The workbook in this task contains 2024 data only, but the pipeline is year-agnostic.

## Important granularity note

The source file contains **monthly** FIN rows. The validation logic compares the annual FIN-root sets from the source and the result at the current file's granularity, without relying on any hardcoded expected count.

## Pandas notebook

### Run on Windows

From the project folder:

```bat
run_notebook.cmd
```

Or manually:

```bat
py -3 -m pip install -r requirements.txt
py -3 -m notebook bom_explosion_pandas_notebook.ipynb
```

### Output

The notebook writes:

- `bom_explosion_pandas_result.xlsx`

### Notebook validation

The notebook prints a FIN coverage summary and checks that:

- the output column order is correct;
- all root rows are labeled `FIN`;
- the annual FIN roots in the source and in the result match exactly.

## PostgreSQL pipeline

The PostgreSQL build is fully automated and runs from one command.

### What the launcher does

`run_postgresql.cmd`:

1. finds `psql.exe` automatically;
2. connects to the local PostgreSQL server;
3. creates database `bom_db` if needed;
4. creates the raw table;
5. loads `task_2_data_ex.csv` from the same folder;
6. builds the monthly recursive explosion;
7. aggregates the result to annual level.

### Run on Windows

From the project folder:

```bat
run_postgresql.cmd
```

### Output views

The PostgreSQL script creates:

- `public.bom_clean`
- `public.bom_explosion_monthly`
- `public.bom_explosion_yearly`

The main result is `public.bom_explosion_yearly`.

## SQL validation

After the main PostgreSQL script has run, execute:

```bat
run_validation.cmd
```

or run `validate_bom_postgresql.sql` in `psql`.

The validation script checks that:

- the annual FIN-root set in the source matches the result exactly;
- no source annual FIN roots are missing in the output;
- no extra FIN roots appear in the output;
- there are no null keys in the final annual result.

## Final output columns

All output columns are lowercase:

`plant, fin_material_id, fin_material_release_type, fin_material_production_type, fin_production_quantity, prod_material_id, prod_material_release_type, prod_material_production_type, prod_material_production_quantity, component_id, component_material_release_type, component_material_production_type, component_consumption_quantity, year`

## Business logic

- `FIN` rows are treated as roots.
- Only `PROD` components are expanded recursively.
- `ADD` and `RM` are treated as leaves.
- Recursion happens inside each `(plant, year, month)` slice.
- Annual output is produced by summing the monthly exploded rows.

## Practical check

For this dataset, the validation should show that the source and result FIN-root sets match at the annual level.

The exact counts depend on the input file, so the scripts do not rely on any hardcoded expected number.
