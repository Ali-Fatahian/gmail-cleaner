@echo off
:: ─────────────────────────────────────────────────────────────────────────────
:: Gmail Cleaner — Windows launcher
:: Double-click this file to start the app. A browser window will open.
:: ─────────────────────────────────────────────────────────────────────────────

:: Move to the folder where this script lives
cd /d "%~dp0"

set APP_FILE=gmail_cleaner_ui.py
set VENV_DIR=.venv

:: Check Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Please install it from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

:: Check the app file is present
if not exist "%APP_FILE%" (
    echo Error: %APP_FILE% not found.
    echo Make sure it is in the same folder as this launcher.
    pause
    exit /b 1
)

:: Create virtual environment on first run
if not exist "%VENV_DIR%\" (
    echo First run - setting up environment. This takes about a minute...
    python -m venv "%VENV_DIR%"
)

:: Activate venv
call "%VENV_DIR%\Scripts\activate.bat"

:: Install / upgrade dependencies
echo Checking dependencies...
pip install --quiet --upgrade streamlit python-dotenv

:: Launch
echo Starting Gmail Cleaner...
streamlit run "%APP_FILE%" --server.headless true --browser.gatherUsageStats false
