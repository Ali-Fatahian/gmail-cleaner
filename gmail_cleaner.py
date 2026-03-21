#!/usr/bin/env python3
"""
gmail_cleaner.py
----------------
Deletes Gmail messages matching specified sender addresses via IMAP.
Changes are synced to Google's servers (not just local Mail.app).

SETUP (required before first run):
1. Enable 2-Step Verification on your Google account:
   https://myaccount.google.com/security
2. Generate an App Password:
   https://myaccount.google.com/apppasswords
   (select "Mail" and your device, then copy the 16-char password)
3. Set your credentials below or export them as environment variables:
   export GMAIL_ADDRESS="you@gmail.com"
   export GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"
"""

import imaplib
import email
import os
import sys
from email.header import decode_header
from dotenv import load_dotenv

load_dotenv()

# ─── CONFIGURATION ────────────────────────────────────────────────────────────

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

# Senders to delete — add as many as you like
SENDERS_TO_DELETE = os.getenv("SENDERS_TO_DELETE")

# Mailbox folders to scan (Gmail names)
# Common options: "INBOX", "[Gmail]/Spam", "[Gmail]/Promotions"
FOLDERS_TO_SCAN = [
    "INBOX",
    "[Gmail]/Spam",
    "IMPORTANT",
    "ARCHIVE"
]

# Set to True for a dry run — lists emails but does NOT delete them
DRY_RUN = False

# If True, permanently deletes (also clears from Trash).
# If False, moves to Trash only (recoverable for ~30 days).
PERMANENTLY_DELETE = True

# ─── HELPERS ──────────────────────────────────────────────────────────────────

IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993


def decode_str(value):
    """Decode an encoded email header value to a plain string."""
    if value is None:
        return ""
    parts = decode_header(value)
    result = []
    for part, charset in parts:
        if isinstance(part, bytes):
            try:
                result.append(part.decode(charset or "utf-8", errors="replace"))
            except (LookupError, UnicodeDecodeError):
                result.append(part.decode("utf-8", errors="replace"))
        else:
            result.append(part)
    return "".join(result)


def get_message_info(mail, uid):
    """Fetch From / Subject for display."""
    res, data = mail.uid("fetch", uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
    if res != "OK" or not data or not data[0]:
        return "<unknown>", "<unknown>", "<unknown>"
    msg = email.message_from_bytes(data[0][1])
    return (
        decode_str(msg.get("From", "")),
        decode_str(msg.get("Subject", "")),
        decode_str(msg.get("Date", "")),
    )


def move_to_trash(mail, uid):
    """Move a message to Gmail Trash folder."""
    mail.uid("copy", uid, "[Gmail]/Trash")
    mail.uid("store", uid, "+FLAGS", "\\Deleted")
    mail.expunge()


def delete_from_trash(mail):
    """Permanently delete all messages currently in Trash."""
    mail.select("[Gmail]/Trash")
    _, data = mail.uid("search", None, "ALL")
    if data and data[0]:
        for uid in data[0].split():
            mail.uid("store", uid, "+FLAGS", "\\Deleted")
        mail.expunge()
    print("  ✓ Trash permanently emptied.")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    if GMAIL_ADDRESS == "your_email@gmail.com" or GMAIL_APP_PASSWORD == "your_app_password_here":
        print("ERROR: Please set your GMAIL_ADDRESS and GMAIL_APP_PASSWORD.")
        print("       Either edit the script directly or export them as environment variables.")
        sys.exit(1)

    if not SENDERS_TO_DELETE:
        print("ERROR: SENDERS_TO_DELETE list is empty. Add at least one sender address.")
        sys.exit(1)

    mode_label = "DRY RUN (no changes)" if DRY_RUN else "LIVE (will delete)"
    print(f"\n{'='*60}")
    print(f"  Gmail Cleaner  |  Mode: {mode_label}")
    print(f"{'='*60}")
    print(f"  Account  : {GMAIL_ADDRESS}")
    print(f"  Senders  : {', '.join(SENDERS_TO_DELETE)}")
    print(f"  Folders  : {', '.join(FOLDERS_TO_SCAN)}")
    print(f"  Permanent: {PERMANENTLY_DELETE}")
    print(f"{'='*60}\n")

    try:
        mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
        mail.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        print("✓ Logged in successfully.\n")
    except imaplib.IMAP4.error as e:
        print(f"✗ Login failed: {e}")
        print("  → Make sure you're using an App Password, not your regular password.")
        sys.exit(1)

    total_found = 0
    total_deleted = 0

    for folder in FOLDERS_TO_SCAN:
        print(f"─── Scanning folder: {folder} ───")
        try:
            res, _ = mail.select(folder)
            if res != "OK":
                print(f"  ⚠ Could not open folder '{folder}', skipping.\n")
                continue
        except Exception as e:
            print(f"  ⚠ Error opening folder '{folder}': {e}\n")
            continue

        for sender in SENDERS_TO_DELETE:
            search_criterion = f'(FROM "{sender}")'
            res, data = mail.uid("search", None, search_criterion)
            if res != "OK" or not data or not data[0]:
                print(f"  No messages from {sender}")
                continue

            uids = data[0].split()
            print(f"  Found {len(uids)} message(s) from {sender}")
            total_found += len(uids)

            for uid in uids:
                frm, subject, date = get_message_info(mail, uid)
                print(f"    [{uid.decode()}] {date[:16]}  |  {subject[:50]}")

                if not DRY_RUN:
                    try:
                        move_to_trash(mail, uid)
                        total_deleted += 1
                    except Exception as e:
                        print(f"      ✗ Failed to delete: {e}")

        print()

    # Permanently purge from Trash if requested
    if not DRY_RUN and PERMANENTLY_DELETE and total_deleted > 0:
        print("─── Permanently purging Trash ───")
        try:
            delete_from_trash(mail)
        except Exception as e:
            print(f"  ⚠ Could not purge Trash: {e}")

    mail.logout()

    print(f"{'='*60}")
    if DRY_RUN:
        print(f"  DRY RUN complete. {total_found} message(s) would be deleted.")
        print(f"  Set DRY_RUN = False in the script to actually delete them.")
    else:
        print(f"  Done. {total_deleted} / {total_found} message(s) deleted.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
