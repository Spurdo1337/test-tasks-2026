@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

echo ==== BOM SQL validation ====

set "PSQL_EXE="
for /f "delims=" %%I in ('where psql.exe 2^>nul') do (
    if not defined PSQL_EXE set "PSQL_EXE=%%I"
)

if not defined PSQL_EXE (
    for %%D in (
        "%ProgramFiles%\PostgreSQL\18\bin"
        "%ProgramFiles%\PostgreSQL\17\bin"
        "%ProgramFiles%\PostgreSQL\16\bin"
        "%ProgramFiles%\PostgreSQL\15\bin"
        "%ProgramFiles(x86)%\PostgreSQL\18\bin"
        "%ProgramFiles(x86)%\PostgreSQL\17\bin"
        "%ProgramFiles(x86)%\PostgreSQL\16\bin"
        "%ProgramFiles(x86)%\PostgreSQL\15\bin"
        "%AppData%\DBeaverData\drivers\clients\postgresql\win\18"
        "%AppData%\DBeaverData\drivers\clients\postgresql\win\17"
        "%AppData%\DBeaverData\drivers\clients\postgresql\win\16"
        "%AppData%\DBeaverData\drivers\clients\postgresql\win\15"
    ) do (
        if not defined PSQL_EXE if exist "%%~D\psql.exe" (
            set "PSQL_EXE=%%~D\psql.exe"
        )
    )
)

if not defined PSQL_EXE (
    echo ERROR: psql.exe was not found.
    echo Install PostgreSQL client tools or add psql.exe to PATH.
    pause
    exit /b 1
)

set "SQL_FILE=%~dp0validate_bom_postgresql.sql"
if not exist "%SQL_FILE%" (
    echo ERROR: validate_bom_postgresql.sql not found.
    pause
    exit /b 1
)

echo Using psql: %PSQL_EXE%
echo Running validation against bom_db...
echo.

"%PSQL_EXE%" -h localhost -p 5432 -U postgres -d bom_db -v ON_ERROR_STOP=1 -f "%SQL_FILE%"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
    echo SQL validation failed with exit code %EXIT_CODE%.
    pause
    exit /b %EXIT_CODE%
)

echo SQL validation completed successfully.
pause
exit /b 0
