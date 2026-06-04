# Student Rooms Project

This project loads room and student data from JSON files into PostgreSQL and then runs analytical SQL queries.

## Features

- PostgreSQL schema for a many-to-one relationship
- JSON loaders with validation
- Transactional import service
- Report queries executed fully in PostgreSQL
- JSON and XML export
- Separate JSON file for each required query

## Project structure

- `input_data/` — source JSON files
- `output_data/` — generated report files

## Run in VS Code on Windows

Open the project folder in VS Code and run exactly this command in the integrated terminal:

```powershell
docker-compose up --build
```

That is the only required command.

## What the command does

- starts PostgreSQL in Docker on port `5436`
- starts the application container
- reads `input_data/rooms.json` and `input_data/students.json`
- imports data into the database
- executes the analytical SQL queries
- writes separate JSON files into `output_data/`

## Output files

After a successful run, `output_data/` contains:

- `rooms_student_count.json`
- `rooms_smallest_avg_age.json`
- `rooms_largest_age_diff.json`
- `rooms_mixed_sex.json`
