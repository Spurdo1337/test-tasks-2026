@echo off
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "DB_NAME=bom_db"
set "CSV_PATH=%SCRIPT_DIR%task_2_data_ex.csv"
set "SQL_FILE=%SCRIPT_DIR%bom_explosion_postgresql.sql"

if not exist "%CSV_PATH%" (
    echo ERROR: CSV file not found: %CSV_PATH%
    exit /b 1
)

set "CSV_PATH=%CSV_PATH:\=/%"

set "PSQL_EXE="
for /f "delims=" %%I in ('where psql 2^>nul') do (
    set "PSQL_EXE=%%I"
    goto :psql_found
)

for %%I in (
    "%ProgramFiles%\PostgreSQL\18\bin\psql.exe"
    "%ProgramFiles%\PostgreSQL\17\bin\psql.exe"
    "%ProgramFiles%\PostgreSQL\16\bin\psql.exe"
    "%ProgramFiles%\PostgreSQL\15\bin\psql.exe"
    "%ProgramFiles(x86)%\PostgreSQL\18\bin\psql.exe"
    "%ProgramFiles(x86)%\PostgreSQL\17\bin\psql.exe"
    "%ProgramFiles(x86)%\PostgreSQL\16\bin\psql.exe"
    "%ProgramFiles(x86)%\PostgreSQL\15\bin\psql.exe"
) do (
    if exist %%~I (
        set "PSQL_EXE=%%~I"
        goto :psql_found
    )
)

:psql_found
if not defined PSQL_EXE (
    echo ERROR: psql.exe was not found. Install PostgreSQL client tools or add psql to PATH.
    exit /b 1
)

echo Using psql: %PSQL_EXE%
echo Project folder: %SCRIPT_DIR%

"%PSQL_EXE%" -h localhost -p 5432 -U postgres -d postgres -v "db_name=%DB_NAME%" -v "csv_path=%CSV_PATH%" -f "%SQL_FILE%"
if errorlevel 1 exit /b 1

echo PostgreSQL build completed successfully.
endlocal
