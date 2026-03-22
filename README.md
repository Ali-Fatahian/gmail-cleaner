# 📧 Gmail Cleaner

I built this for myself because I was tired of manually deleting hundreds of emails one by one. It does the job well enough that I figured I'd clean it up and share it. If your inbox looks anything like mine did, hopefully it helps.

It's a simple desktop app to bulk-delete Gmail emails by sender, subject, or age — with a clean browser-based UI. No coding required to use it.

![Python](https://img.shields.io/badge/Python-3.8+-blue) ![Streamlit](https://img.shields.io/badge/UI-Streamlit-red) ![Platform](https://img.shields.io/badge/Platform-Mac%20%7C%20Windows%20%7C%20Linux-lightgrey)

---

## What it does

- Connects to your Gmail via IMAP (no third-party access, no OAuth dance)
- Searches across any folder — Inbox, Spam, Promotions, custom labels
- Filters by sender address, subject keyword, and/or email age
- Preview results before deleting anything (dry run mode on by default)
- Move to Trash, or permanently delete (purges Trash too)
- Cancel mid-deletion if needed

---

## Requirements

- Python 3.8 or later
- A Gmail account with **2-Step Verification** enabled
- A **Google App Password** (your regular password won't work — see below)

---

## Installation

### 1. Install Python

**Mac:** Open Terminal (Cmd+Space → type Terminal) and run:
```bash
python3 --version
```
If you see a version number, you already have it. Otherwise download it from [python.org/downloads](https://www.python.org/downloads/).

**Windows:** Download from [python.org/downloads](https://www.python.org/downloads/).
> ⚠️ During installation, check **"Add Python to PATH"** before clicking Install. This is required.

**Linux (Ubuntu/Debian):**
```bash
sudo apt install python3 python3-venv
```
**Linux (Fedora):**
```bash
sudo dnf install python3
```

---

### 2. Download the files

Put all of these in the same folder (e.g. your Desktop):

```
gmail_cleaner_ui.py
launch_gmail_cleaner.command   ← Mac
launch_gmail_cleaner.bat       ← Windows
launch_gmail_cleaner.sh        ← Linux
```

---

### 3. One-time setup

**Mac — give the launcher permission to run:**

1. Press **Cmd+Space**, type **Terminal**, press Enter
2. Drag `launch_gmail_cleaner.command` into the Terminal window — the path fills in automatically
3. Type `chmod +x ` (with a space) before the path, so it looks like:
   ```
   chmod +x /path/to/launch_gmail_cleaner.command
   ```
4. Press **Enter**

**Windows — allow the launcher to run:**

1. Double-click `launch_gmail_cleaner.bat`
2. If a blue "Windows protected your PC" popup appears, click **More info**, then **Run anyway**
3. That's it — Windows only asks this once

**Linux — give the launcher permission to run:**
```bash
chmod +x launch_gmail_cleaner.sh
```
Then double-click it and choose **Run as Program**.

---

### 4. Launch the app

| Platform | Double-click this file |
|----------|------------------------|
| Mac      | `launch_gmail_cleaner.command` |
| Windows  | `launch_gmail_cleaner.bat` |
| Linux    | `launch_gmail_cleaner.sh` |

A terminal window will open, install dependencies automatically, then open the app in your browser. The **first launch takes about a minute** — after that it starts instantly.

**To close the app:** Close the browser tab, then close the terminal window.

---

## Optional: pre-fill your credentials

Create a `.env` file in the same folder to avoid typing your details every time:

```env
GMAIL_ADDRESS=you@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
SENDERS_TO_DELETE=noreply@newsletters.com,news@somesite.com
```

The app will automatically fill in your email, password, and sender list on startup.

---

## How to get a Google App Password

Gmail requires an App Password instead of your regular password for IMAP access.

1. Make sure **2-Step Verification** is enabled on your account:
   [myaccount.google.com/security](https://myaccount.google.com/security)

2. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)

3. Give it a name like "Gmail Cleaner" and click **Create**

4. Copy the 16-character password — paste it into the app or your `.env` file

---

## Privacy

Your credentials are used only to connect to Gmail via IMAP and are never stored or sent anywhere. The app runs entirely on your own computer.

---

## License

MIT
