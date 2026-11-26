@echo off
setlocal
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%.venv\Scripts\python.exe" (
    echo Create .venv and install requirements.txt first. See README.md. 1>&2
    exit /b 1
)
set "PYTHONPATH=%PROJECT_DIR%;%PYTHONPATH%"
"%PROJECT_DIR%.venv\Scripts\python.exe" -m src.main %*
exit /b %errorlevel%
