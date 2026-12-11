@echo off
REM GHS Alert Prioritisation launcher for Windows. It always starts THIS folder's code.
setlocal EnableExtensions
cd /d "%~dp0"
set "APP_PORT=8501"
set "APP_VERSION=not a Git checkout"

REM Show which saved Git version is about to run, when Git is available.
where git >nul 2>&1
if not errorlevel 1 (
    for /f %%V in ('git rev-parse --short HEAD 2^>nul') do set "APP_VERSION=%%V"
)

echo.
echo ============================================================
echo  GHS Alert Prioritisation is starting from:
echo  %CD%
echo  Git version: %APP_VERSION%
echo  Open: http://localhost:%APP_PORT%
echo  Leave this window open while using the app.
echo  The first time, the Home page asks you to create the administrator.
echo ============================================================
echo.

REM A new computer gets an isolated Python environment on its first launch.
if not exist ".venv\Scripts\python.exe" (
    echo Creating the project environment. This happens only once...
    python -m venv .venv
    if errorlevel 1 (
        echo Python 3.10 or later is required. Install it, then run this file again.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Requirements could not be installed. Check the Internet connection and try again.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -m streamlit run dashboard\app.py --server.port %APP_PORT%
