#!/usr/bin/env python3
"""
gmail_cleaner_ui.py
-------------------
Streamlit UI for cleaning Gmail via IMAP.

Install deps:
    pip install streamlit python-dotenv

Run:
    streamlit run gmail_cleaner_ui.py

Optional .env file (place next to this script):
    GMAIL_ADDRESS=you@gmail.com
    GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
    SENDERS_TO_DELETE=noreply@foo.com,news@bar.com
"""

import imaplib
import email
import os
import re
from email.header import decode_header
from datetime import datetime, timedelta, timezone

import streamlit as st
from dotenv import load_dotenv

# Load .env — searches current directory and parents automatically
load_dotenv()

ENV_EMAIL    = os.getenv("GMAIL_ADDRESS", "")
ENV_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
ENV_SENDERS  = [s.strip().strip("[]'\"") for s in os.getenv("SENDERS_TO_DELETE", "").split(",") if s.strip().strip("[]'\"")]

# ─── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Gmail Cleaner",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Session state defaults ───────────────────────────────────────────────────

def init_state():
    defaults = {
        "mail": None,
        "connected": False,
        "folders": [],
        "scan_results": [],       # list of dicts
        "selected_uids": set(),   # set of (folder, uid) tuples
        # Pre-populate senders from .env if available, otherwise one blank row
        "senders": ENV_SENDERS if ENV_SENDERS else [""],
        "last_error": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    # Seed the individual sender widget keys (sender_0, sender_1, …) from ENV
    # exactly once per browser session, overwriting any empty defaults Streamlit
    # may have already placed there.
    if "env_seeded" not in st.session_state and ENV_SENDERS:
        st.session_state["env_seeded"] = True
        st.session_state["senders"] = ENV_SENDERS
        for idx, val in enumerate(ENV_SENDERS):
            st.session_state[f"sender_{idx}"] = val
    elif "env_seeded" not in st.session_state:
        st.session_state["env_seeded"] = True
        for idx, val in enumerate(st.session_state["senders"]):
            st.session_state[f"sender_{idx}"] = val

init_state()

# ─── IMAP helpers ─────────────────────────────────────────────────────────────

IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993


def decode_str(value):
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
            result.append(str(part))
    return "".join(result)


def imap_connect(email_addr, app_password):
    mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
    mail.login(email_addr, app_password)
    return mail


def decode_modified_utf7(name: str) -> str:
    """Decode an IMAP Modified UTF-7 folder name (RFC 3501) to a plain Unicode string.

    IMAP encodes non-ASCII characters as &<base64 of UTF-16BE>-
    Plain '&' is escaped as '&-'.
    """
    import base64
    result = []
    i = 0
    while i < len(name):
        if name[i] == "&":
            j = name.find("-", i + 1)
            if j == -1:
                result.append(name[i:])
                break
            encoded = name[i + 1:j]
            if encoded == "":          # "&-" → literal "&"
                result.append("&")
            else:
                # Pad to multiple of 4, then decode base64 → UTF-16BE
                pad = (4 - len(encoded) % 4) % 4
                try:
                    raw = base64.b64decode(encoded + "=" * pad)
                    result.append(raw.decode("utf-16-be"))
                except Exception:
                    result.append(name[i:j + 1])   # leave as-is on error
            i = j + 1
        else:
            result.append(name[i])
            i += 1
    return "".join(result)


def fetch_folders(mail):
    """Return a cleaned list of folder names, with Modified UTF-7 decoded."""
    _, folder_list = mail.list()
    folders = []
    for item in folder_list:
        if item is None:
            continue
        decoded = item.decode() if isinstance(item, bytes) else item
        # Extract the folder name after the delimiter
        parts = decoded.split('"."')
        if len(parts) >= 2:
            name = parts[-1].strip().strip('"')
        else:
            # Fallback: grab last token
            name = decoded.rsplit(" ", 1)[-1].strip().strip('"')
        if name:
            folders.append(name)   # keep raw IMAP name; decode only at display time
    return sorted(folders)


def parse_date(date_str):
    """Try to parse email Date header into a datetime object."""
    if not date_str:
        return None
    # Strip timezone name in parentheses like "(UTC)"
    date_str = re.sub(r"\s*\([^)]*\)\s*$", "", date_str.strip())
    formats = [
        "%a, %d %b %Y %H:%M:%S %z",
        "%d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S",
        "%d %b %Y %H:%M:%S",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None


def fetch_message_info(mail, uid):
    res, data = mail.uid("fetch", uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
    if res != "OK" or not data or not data[0]:
        return {}, ""
    raw = data[0][1]
    msg = email.message_from_bytes(raw)
    frm = decode_str(msg.get("From", ""))
    subject = decode_str(msg.get("Subject", ""))
    date_str = decode_str(msg.get("Date", ""))
    parsed_date = parse_date(date_str)
    return {
        "from": frm,
        "subject": subject,
        "date_str": date_str,
        "date": parsed_date,
    }, raw


def build_search_criteria(senders, subject_kw, older_than_days):
    """Build an IMAP search query from the given filters."""
    criteria_parts = []

    active_senders = [s.strip() for s in senders if s.strip()]
    active_subject = subject_kw.strip() if subject_kw else ""
    use_date = older_than_days and older_than_days > 0

    if not active_senders and not active_subject and not use_date:
        return None  # no filters = refuse to scan everything

    # Combine sender conditions with OR
    if active_senders:
        if len(active_senders) == 1:
            sender_query = f'FROM "{active_senders[0]}"'
        else:
            # Build nested OR: (OR (FROM a) (OR (FROM b) (FROM c)))
            sender_query = f'FROM "{active_senders[-1]}"'
            for s in reversed(active_senders[:-1]):
                sender_query = f'(OR (FROM "{s}") ({sender_query}))'
        criteria_parts.append(sender_query)

    if active_subject:
        criteria_parts.append(f'SUBJECT "{active_subject}"')

    if use_date:
        cutoff = datetime.now(timezone.utc) - timedelta(days=older_than_days)
        date_str = cutoff.strftime("%d-%b-%Y")
        criteria_parts.append(f"BEFORE {date_str}")

    return " ".join(criteria_parts)


def run_scan(mail, folders, senders, subject_kw, older_than_days):
    criteria = build_search_criteria(senders, subject_kw, older_than_days)
    if criteria is None:
        return None, "Please add at least one filter (sender, subject, or date)."

    results = []
    for folder in folders:
        try:
            res, _ = mail.select(f'"{folder}"')
            if res != "OK":
                continue
        except Exception:
            continue

        res, data = mail.uid("search", None, criteria)
        if res != "OK" or not data or not data[0]:
            continue

        uids = [u for u in data[0].split() if u]
        for uid in uids:
            info, _ = fetch_message_info(mail, uid)
            results.append({
                "folder": folder,
                "uid": uid.decode() if isinstance(uid, bytes) else uid,
                "from": info.get("from", ""),
                "subject": info.get("subject", ""),
                "date": info.get("date"),
                "date_str": info.get("date_str", ""),
            })

    return results, None


def delete_messages(mail, items, permanently_delete):
    """Delete a list of {folder, uid} items. Returns (success_count, errors)."""
    # Group by folder
    by_folder = {}
    for item in items:
        by_folder.setdefault(item["folder"], []).append(item["uid"])

    success = 0
    errors = []
    # Track Message-IDs of moved messages so we can find & purge only them in Trash
    moved_message_ids = []

    for folder, uids in by_folder.items():
        try:
            mail.select(f'"{folder}"')
        except Exception as e:
            errors.append(f"Could not select {folder}: {e}")
            continue

        for uid in uids:
            uid_bytes = uid.encode() if isinstance(uid, str) else uid
            try:
                # Grab Message-ID before moving (needed to find it in Trash)
                if permanently_delete:
                    res, hdr_data = mail.uid("fetch", uid_bytes, "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])")
                    if res == "OK" and hdr_data and hdr_data[0]:
                        msg = email.message_from_bytes(hdr_data[0][1])
                        mid = msg.get("Message-ID", "").strip()
                        if mid:
                            moved_message_ids.append(mid)

                # Move to Trash, then mark deleted in source folder
                mail.uid("copy", uid_bytes, "[Gmail]/Trash")
                mail.uid("store", uid_bytes, "+FLAGS", "\\Deleted")
                success += 1
            except Exception as e:
                errors.append(f"UID {uid}: {e}")

        mail.expunge()

    # Permanently purge only the specific messages we just moved to Trash
    if permanently_delete and moved_message_ids:
        try:
            mail.select('"[Gmail]/Trash"')
            for mid in moved_message_ids:
                # Search Trash for this specific Message-ID
                safe_mid = mid.replace('"', '')
                res, data = mail.uid("search", None, f'HEADER Message-ID "{safe_mid}"')
                if res == "OK" and data and data[0]:
                    for trash_uid in data[0].split():
                        mail.uid("store", trash_uid, "+FLAGS", "\\Deleted")
            mail.expunge()
        except Exception as e:
            errors.append(f"Could not purge from Trash: {e}")

    return success, errors


# ─── Sidebar: credentials ─────────────────────────────────────────────────────

with st.sidebar:
    st.title("📧 Gmail Cleaner")
    st.markdown("---")
    st.subheader("🔐 Account")

    email_input = st.text_input(
        "Gmail address",
        value=ENV_EMAIL,
        placeholder="you@gmail.com",
        key="email_input",
    )
    password_input = st.text_input(
        "App Password",
        value=ENV_PASSWORD,
        type="password",
        placeholder="xxxx xxxx xxxx xxxx",
        key="password_input",
        help="Generate at myaccount.google.com/apppasswords (requires 2FA enabled)",
    )

    col1, col2 = st.columns(2)
    connect_btn = col1.button(
        "Connect" if not st.session_state.connected else "Reconnect",
        use_container_width=True,
        type="primary",
    )
    disconnect_btn = col2.button(
        "Disconnect",
        use_container_width=True,
        disabled=not st.session_state.connected,
    )

    if connect_btn:
        if not email_input or not password_input:
            st.error("Enter both email and App Password.")
        else:
            with st.spinner("Connecting…"):
                try:
                    mail = imap_connect(email_input, password_input)
                    folders = fetch_folders(mail)
                    st.session_state.mail = mail
                    st.session_state.connected = True
                    st.session_state.folders = folders
                    st.session_state.scan_results = []
                    st.session_state.selected_uids = set()
                    st.session_state.last_error = ""
                    st.rerun()
                except imaplib.IMAP4.error as e:
                    st.session_state.connected = False
                    st.error(f"Login failed: {e}")

    if disconnect_btn:
        if st.session_state.mail:
            try:
                st.session_state.mail.logout()
            except Exception:
                pass
        st.session_state.mail = None
        st.session_state.connected = False
        st.session_state.folders = []
        st.session_state.scan_results = []
        st.rerun()

    if st.session_state.connected:
        st.success("✅ Connected")
    else:
        st.info("Not connected")

    st.markdown("---")
    st.caption(
        "App Passwords are generated at [myaccount.google.com/apppasswords]"
        "(https://myaccount.google.com/apppasswords). "
        "Your credentials are never stored."
    )

# ─── Main area ────────────────────────────────────────────────────────────────

if not st.session_state.connected:
    st.markdown("## Welcome to Gmail Cleaner 🧹")
    st.markdown(
        "Connect your Gmail account in the sidebar to get started. "
        "You'll need a **Google App Password** — your regular password won't work."
    )
    with st.expander("How to create an App Password"):
        st.markdown("""
1. Make sure **2-Step Verification** is enabled on your Google account:
   [myaccount.google.com/security](https://myaccount.google.com/security)

2. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)

3. Select **Mail** and your device, then click **Generate**

4. Copy the 16-character password and paste it in the sidebar

Your credentials are used only to connect via IMAP and are never saved to disk.
        """)
    st.stop()

# Tabs
tab_search, tab_results = st.tabs(["🔍 Search", "📋 Results"])

# ─── Search tab ───────────────────────────────────────────────────────────────

with tab_search:
    st.subheader("Folders to scan")
    all_folders = st.session_state.folders

    # Sensible defaults pre-selected
    default_selected = [f for f in all_folders if f in ("INBOX", "[Gmail]/Spam", "[Gmail]/Promotions")]
    selected_folders = st.multiselect(
        "Select one or more folders",
        options=all_folders,
        default=default_selected,
        placeholder="Choose folders…",
        format_func=decode_modified_utf7,   # show human-readable name; raw name used internally
    )

    st.markdown("---")
    st.subheader("Filters")
    st.caption("At least one filter is required. Results must match **all** active filters.")

    # ── Sender filter ──
    st.markdown("**By sender address**")

    def add_sender():
        st.session_state.senders.append("")

    def remove_sender(i):
        st.session_state.senders.pop(i)

    for idx in range(len(st.session_state.senders)):
        cols = st.columns([8, 1])
        st.session_state.senders[idx] = cols[0].text_input(
            f"Sender {idx + 1}",
            key=f"sender_{idx}",
            placeholder="e.g. noreply@newsletters.com",
            label_visibility="collapsed",
        )
        if cols[1].button("✕", key=f"rm_sender_{idx}", help="Remove", disabled=len(st.session_state.senders) <= 1):
            remove_sender(idx)
            st.rerun()

    st.button("＋ Add sender", on_click=add_sender)

    # ── Subject filter ──
    st.markdown("**By subject keyword**")
    subject_kw = st.text_input(
        "Subject contains",
        placeholder="e.g. Unsubscribe",
        label_visibility="collapsed",
    )

    # ── Date filter ──
    st.markdown("**By age**")
    use_date_filter = st.checkbox("Only emails older than…")
    older_than_days = None
    if use_date_filter:
        older_than_days = st.number_input(
            "Days old",
            min_value=1,
            max_value=3650,
            value=90,
            step=1,
            help="e.g. 90 = delete emails older than 90 days",
        )

    st.markdown("---")
    st.subheader("Options")
    dry_run = st.toggle("Dry run (preview only — no emails will be deleted)", value=True)
    permanently_delete = st.toggle(
        "Permanently delete (purges Trash too)",
        value=False,
        disabled=dry_run,
        help="If off, emails are moved to Trash and recoverable for ~30 days.",
    )

    st.markdown("")
    scan_btn = st.button(
        "🔍 Scan",
        type="primary",
        disabled=not selected_folders,
        use_container_width=False,
    )

    if scan_btn:
        if not selected_folders:
            st.warning("Select at least one folder.")
        else:
            with st.spinner("Scanning…"):
                results, err = run_scan(
                    st.session_state.mail,
                    selected_folders,
                    st.session_state.senders,
                    subject_kw,
                    older_than_days if use_date_filter else None,
                )
            if err:
                st.error(err)
            else:
                st.session_state.scan_results = results
                st.session_state.selected_uids = {
                    (r["folder"], r["uid"]) for r in results
                }
                st.session_state.success_message = ""
                if results:
                    st.success(f"Found **{len(results)}** message(s). Switch to the **📋 Results** tab above to review and delete.")
                else:
                    st.info("No messages matched your filters.")

# ─── Results tab ──────────────────────────────────────────────────────────────

with tab_results:
    results = st.session_state.scan_results

    # Show persistent success banner BEFORE the early-exit guard so it
    # survives even when all messages have just been deleted (results=[]).
    if st.session_state.get("success_message"):
        st.success(st.session_state.success_message)

    if not results:
        if not st.session_state.get("success_message"):
            st.info("No results yet — run a scan in the 🔍 Search tab first.")
        st.stop()

    st.subheader(f"Found {len(results)} message(s)")

    # ── Select all / none ──
    col_all, col_none, col_spacer = st.columns([1, 1, 6])
    if col_all.button("Select all"):
        st.session_state.selected_uids = {(r["folder"], r["uid"]) for r in results}
        st.rerun()
    if col_none.button("Deselect all"):
        st.session_state.selected_uids = set()
        st.rerun()

    st.markdown("")

    # ── Per-row checkboxes ──
    header_cols = st.columns([0.5, 2, 2, 3, 1.5])
    header_cols[0].markdown("**✓**")
    header_cols[1].markdown("**Folder**")
    header_cols[2].markdown("**From**")
    header_cols[3].markdown("**Subject**")
    header_cols[4].markdown("**Date**")
    st.markdown("---")

    for i, row in enumerate(results):
        key = (row["folder"], row["uid"])
        checked = key in st.session_state.selected_uids
        cols = st.columns([0.5, 2, 2, 3, 1.5])

        new_checked = cols[0].checkbox("Select", value=checked, key=f"chk_{i}", label_visibility="collapsed")
        if new_checked != checked:
            if new_checked:
                st.session_state.selected_uids.add(key)
            else:
                st.session_state.selected_uids.discard(key)
            st.rerun()

        cols[1].caption(row["folder"])
        cols[2].caption(row["from"][:40])
        cols[3].caption(row["subject"][:60] or "(no subject)")
        date_display = row["date"].strftime("%b %d, %Y") if row["date"] else row["date_str"][:16]
        cols[4].caption(date_display)

    st.markdown("---")

    selected_count = len(st.session_state.selected_uids)
    st.markdown(f"**{selected_count}** message(s) selected.")

    # Build the delete action items
    selected_items = [
        r for r in results
        if (r["folder"], r["uid"]) in st.session_state.selected_uids
    ]

    perm_label = " (permanently)" if permanently_delete else " (move to Trash)"
    delete_label = f"🗑 Delete {selected_count} selected{perm_label}"
    if dry_run:
        delete_label = f"👁 Dry run: would delete {selected_count} selected"

    # ── Persistent state for deletion flow ──
    for _k, _v in [("awaiting_confirm", False), ("deleting", False), ("cancel_requested", False),
                   ("items_to_delete", []), ("success_message", ""), ("delete_errors", [])]:
        if _k not in st.session_state:
            st.session_state[_k] = _v

    # ── Delete button ──
    if st.button(
        delete_label,
        type="primary" if not dry_run else "secondary",
        disabled=selected_count == 0 or st.session_state.deleting,
    ):
        if dry_run:
            st.info(
                f"**Dry run:** {selected_count} message(s) would be deleted. "
                "Disable 'Dry run' in the Search tab to actually delete them."
            )
        else:
            st.session_state.awaiting_confirm = True
            st.session_state.success_message = ""

    # ── Confirmation + deletion (persists across reruns via session state) ──
    if st.session_state.get("awaiting_confirm") and not dry_run:
        is_deleting = st.session_state.get("deleting", False)

        st.warning(
            f"⚠️ You are about to delete **{selected_count}** message(s) "
            f"{'**permanently**' if permanently_delete else '(moved to Trash)'}. "
            "This cannot be undone."
        )
        col_confirm, col_cancel, _ = st.columns([1, 1, 4])

        confirm_clicked = col_confirm.button(
            "⏳ Deleting…" if is_deleting else "✅ Confirm Delete",
            type="primary",
            disabled=is_deleting,
        )
        cancel_clicked = col_cancel.button(
            "⏳ Cancelling…" if st.session_state.get("cancel_requested") else "✕ Cancel",
            type="primary",
            disabled=False,  # always clickable — sets a flag the loop checks
        )

        if confirm_clicked and not is_deleting:
            # Snapshot items now, then rerun to show locked UI before work begins
            st.session_state.items_to_delete = selected_items
            st.session_state.cancel_requested = False
            st.session_state.deleting = True
            st.rerun()

        if cancel_clicked:
            if is_deleting:
                # Signal the running loop to stop after the current email
                st.session_state.cancel_requested = True
            else:
                st.session_state.awaiting_confirm = False
                st.rerun()

        # ── Actual deletion (runs on the rerun where deleting=True) ──
        if is_deleting:
            items_to_delete = st.session_state.items_to_delete
            total = len(items_to_delete)
            errors: list = []
            del_success = 0
            moved_message_ids: list = []
            done = 0

            delete_bar = st.progress(0, text=f"Deleting… 0 / {total}")

            by_folder: dict = {}
            for item in items_to_delete:
                by_folder.setdefault(item["folder"], []).append(item)

            for folder, folder_items in by_folder.items():
                try:
                    st.session_state.mail.select(f'"{folder}"')
                except Exception as e:
                    for item in folder_items:
                        errors.append(f"{item['uid']}: {e}")
                    done += len(folder_items)
                    delete_bar.progress(done / total, text=f"Deleting… {done} / {total}")
                    continue

                for item in folder_items:
                    if st.session_state.get("cancel_requested"):
                        break
                    uid_bytes = item["uid"].encode() if isinstance(item["uid"], str) else item["uid"]
                    try:
                        if permanently_delete:
                            res, hdr = st.session_state.mail.uid(
                                "fetch", uid_bytes,
                                "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])"
                            )
                            if res == "OK" and hdr and hdr[0]:
                                msg = email.message_from_bytes(hdr[0][1])
                                mid = msg.get("Message-ID", "").strip()
                                if mid:
                                    moved_message_ids.append(mid)
                        st.session_state.mail.uid("copy", uid_bytes, "[Gmail]/Trash")
                        st.session_state.mail.uid("store", uid_bytes, "+FLAGS", "\\Deleted")
                        del_success += 1
                    except Exception as e:
                        errors.append(f"UID {item['uid']}: {e}")
                    done += 1
                    delete_bar.progress(done / total, text=f"Deleting… {done} / {total}")

                st.session_state.mail.expunge()
                if st.session_state.get("cancel_requested"):
                    break

            delete_bar.progress(1.0, text=f"Deleted {del_success} / {total}")

            # ── Trash purge with its own progress bar ──
            if permanently_delete and moved_message_ids:
                purge_total = len(moved_message_ids)
                purge_bar = st.progress(0, text=f"Purging from Trash… 0 / {purge_total}")
                try:
                    st.session_state.mail.select('"[Gmail]/Trash"')
                    for p_idx, mid in enumerate(moved_message_ids, 1):
                        safe_mid = mid.replace('"', '')
                        res, data = st.session_state.mail.uid(
                            "search", None, f'HEADER Message-ID "{safe_mid}"'
                        )
                        if res == "OK" and data and data[0]:
                            for trash_uid in data[0].split():
                                st.session_state.mail.uid("store", trash_uid, "+FLAGS", "\\Deleted")
                        purge_bar.progress(
                            p_idx / purge_total,
                            text=f"Purging from Trash… {p_idx} / {purge_total}"
                        )
                    st.session_state.mail.expunge()
                    purge_bar.progress(1.0, text="Trash purge complete")
                except Exception as e:
                    errors.append(f"Trash purge: {e}")

            # ── Finalise ──
            deleted_keys = {(r["folder"], r["uid"]) for r in items_to_delete}
            st.session_state.scan_results = [
                r for r in results if (r["folder"], r["uid"]) not in deleted_keys
            ]
            st.session_state.selected_uids -= deleted_keys

            was_cancelled = st.session_state.get("cancel_requested", False)
            perm_note = " permanently" if permanently_delete else " (moved to Trash)"

            if was_cancelled:
                st.session_state.success_message = (
                    f"⚠️ Cancelled — {del_success} message(s) deleted{perm_note} before stopping."
                )
            elif errors:
                st.session_state.success_message = (
                    f"⚠️ Deleted {del_success} message(s) with {len(errors)} error(s): "
                    + " | ".join(errors[:5])
                )
            else:
                st.session_state.success_message = (
                    f"✅ {del_success} message(s) deleted{perm_note} successfully."
                )

            st.session_state.deleting = False
            st.session_state.awaiting_confirm = False
            st.session_state.cancel_requested = False
            st.session_state.items_to_delete = []
            st.rerun()
