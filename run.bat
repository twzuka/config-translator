@echo off
setlocal
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%.venv\Scripts\python.exe" (
    echo Create .venv and install the project first. See README.md. 1>&2
    exit /b 1
)
"%PROJECT_DIR%.venv\Scripts\python.exe" -m config_translator %*
exit /b %errorlevel%
