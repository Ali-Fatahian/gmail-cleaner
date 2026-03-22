#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# Gmail Cleaner — Mac launcher
# Double-click this file to start the app. A browser window will open.
# ─────────────────────────────────────────────────────────────────────────────

# Move to the folder where this script lives (so relative paths work)
cd "$(dirname "$0")"

APP_FILE="gmail_cleaner_ui.py"
VENV_DIR=".venv"

# ── Check Python is installed ─────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    osascript -e 'display alert "Python 3 not found" message "Please install Python 3 from https://www.python.org/downloads/ and try again." as critical'
    exit 1
fi

# ── Check the app file is present ────────────────────────────────────────────
if [ ! -f "$APP_FILE" ]; then
    osascript -e "display alert \"App file not found\" message \"Make sure '$APP_FILE' is in the same folder as this launcher.\" as critical"
    exit 1
fi

# ── Create virtual environment on first run ───────────────────────────────────
if [ ! -d "$VENV_DIR" ]; then
    echo "First run — setting up environment (this takes about a minute)…"
    python3 -m venv "$VENV_DIR"
fi

# ── Activate venv ─────────────────────────────────────────────────────────────
source "$VENV_DIR/bin/activate"

# ── Install / upgrade dependencies ───────────────────────────────────────────
echo "Checking dependencies…"
pip install --quiet --upgrade streamlit python-dotenv

# ── Launch ───────────────────────────────────────────────────────────────────
echo "Starting Gmail Cleaner…"
streamlit run "$APP_FILE" \
    --server.headless true \
    --browser.gatherUsageStats false
