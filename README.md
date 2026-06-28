# LMS Task 5 - Spark

## Project structure

- `db_init/` — Pagila PostgreSQL init scripts
- `jars/` — JDBC driver location used by Spark
- `work/` — PySpark notebook and script
- `docker-compose.yml` — local environment

## Run

```bash
docker compose up -d
```

Open JupyterLab at `http://127.0.0.1:8888/lab?token=mysecrettoken`, then open `work/task_queries.ipynb` and run all cells.

Results are written to `output/` as CSV files.
