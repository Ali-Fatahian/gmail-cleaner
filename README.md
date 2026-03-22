# Gmail Cleaner — Setup Guide

## What you need

- Mac, Windows, or Linux
- Python 3 installed (free, one-time)
- Your Gmail address + a Google App Password

---

## Step 1 — Install Python (one-time only)

**Mac:** Open Terminal and run `python3 --version`. If you see a version number, you're good.
Otherwise download from [python.org/downloads](https://www.python.org/downloads/).

**Windows:** Download from [python.org/downloads](https://www.python.org/downloads/).
⚠️ During installation, check **"Add Python to PATH"** — this is important.

**Linux (Ubuntu/Debian):**
```
sudo apt install python3 python3-venv
```
**Linux (Fedora):**
```
sudo dnf install python3
```

---

## Step 2 — Put the files in one folder

Make sure these files are all in the same folder (e.g. your Desktop):

```
gmail_cleaner_ui.py
launch_gmail_cleaner.command   ← Mac
launch_gmail_cleaner.bat       ← Windows
launch_gmail_cleaner.sh        ← Linux
```

---

## Step 3 — One-time permission step

**Mac:** You need to give the file permission to run once. Here's how:

1. Press **Cmd+Space**, type **Terminal**, press Enter
2. Drag the `launch_gmail_cleaner.command` file into the Terminal window — the path will fill in automatically
3. Before that path, type `chmod +x ` (with a space after it), so the line looks like:
   ```
   chmod +x /path/to/launch_gmail_cleaner.command
   ```
4. Press **Enter**

After that, just double-click `launch_gmail_cleaner.command` to launch the app anytime.

**Linux:** You need to mark the script as executable once. Open a terminal in the folder and run:
```
chmod +x launch_gmail_cleaner.sh
```
After that, double-click it and choose **Run as Program** (or similar, depending on your desktop).

**Windows:** No extra steps needed.

---

## Step 4 — Launch the app

| Platform | What to double-click |
|----------|----------------------|
| Mac      | `launch_gmail_cleaner.command` |
| Windows  | `launch_gmail_cleaner.bat` |
| Linux    | `launch_gmail_cleaner.sh` |

A terminal window opens briefly, then your browser opens with the app.
The **first launch takes ~1 minute** to install dependencies — after that it's instant.

**To close the app:** Close the browser tab, then close the terminal window.

---

## Optional: pre-fill your credentials with a .env file

Create a file called `.env` in the same folder:

```
GMAIL_ADDRESS=you@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
SENDERS_TO_DELETE=noreply@newsletters.com,news@somesite.com
```

The app will automatically fill in your details on startup.

---

## How to get a Google App Password

1. Enable **2-Step Verification**: [myaccount.google.com/security](https://myaccount.google.com/security)
2. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. Give it a name (e.g. "Gmail Cleaner") and click **Create**
4. Copy the 16-character password into the app (or your `.env` file)

Your regular Gmail password won't work here — App Passwords are required.
