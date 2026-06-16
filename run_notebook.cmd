@echo off
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "REQ_FILE=%SCRIPT_DIR%requirements.txt"
set "NB_FILE=%SCRIPT_DIR%bom_explosion_pandas_notebook.ipynb"

set "PY_EXE="
for /f "delims=" %%I in ('where py 2^>nul') do (
    set "PY_EXE=%%I"
    goto :py_found
)
for /f "delims=" %%I in ('where python 2^>nul') do (
    set "PY_EXE=%%I"
    goto :py_found
)

:py_found
if not defined PY_EXE (
    echo ERROR: Python was not found in PATH.
    exit /b 1
)

echo Using Python: %PY_EXE%
"%PY_EXE%" -m pip install -r "%REQ_FILE%"
if errorlevel 1 exit /b 1

"%PY_EXE%" -m notebook "%NB_FILE%"
if errorlevel 1 exit /b 1

endlocal
