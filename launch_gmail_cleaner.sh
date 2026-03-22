#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# Gmail Cleaner — Linux launcher
# Make executable once with: chmod +x launch_gmail_cleaner.sh
# Then double-click (or right-click → Run as Program) to start the app.
# ─────────────────────────────────────────────────────────────────────────────

cd "$(dirname "$0")"

APP_FILE="gmail_cleaner_ui.py"
VENV_DIR=".venv"

# ── Check Python is installed ─────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    echo "Python 3 not found."
    echo "Install it with:  sudo apt install python3 python3-venv  (Ubuntu/Debian)"
    echo "                  sudo dnf install python3               (Fedora)"
    read -p "Press Enter to exit."
    exit 1
fi

# ── Check the app file is present ────────────────────────────────────────────
if [ ! -f "$APP_FILE" ]; then
    echo "Error: $APP_FILE not found."
    echo "Make sure it is in the same folder as this launcher."
    read -p "Press Enter to exit."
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
