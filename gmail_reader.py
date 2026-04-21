# Gmail se unread emails fetch karne ka module
import imaplib
import email
import os
from email.header import decode_header
from dotenv import load_dotenv

load_dotenv()

def fetch_unread_emails(limit=5):
    """Gmail inbox se unread emails fetch karta hai"""

    # Gmail IMAP server se SSL secure connection banao
    mail = imaplib.IMAP4_SSL("imap.gmail.com")

    # App Password se login karo (normal password kaam nahi karta)
    mail.login(os.getenv("GMAIL_USER"), os.getenv("GMAIL_APP_PASSWORD"))

    # Primary inbox select karo
    mail.select("inbox")

    # Sirf unread/unseen emails search karo
    _, message_ids = mail.search(None, "UNSEEN")
    ids = message_ids[0].split()

    if not ids:
        print("[GMAIL] No unread emails found.")
        return []

    emails = []
    for mid in ids[-limit:]:  # Sirf last N emails lo
        try:
            # Full email RFC822 format mein fetch karo
            _, msg_data = mail.fetch(mid, "(RFC822)")

            # Bytes ko Python email object mein convert karo
            msg = email.message_from_bytes(msg_data[0][1])

            # Subject decode karo — encoded ho sakta hai Base64/UTF-8 mein
            subject = ""
            subject_raw, encoding = decode_header(msg["Subject"] or "")[0]
            if isinstance(subject_raw, bytes):
                # Unknown encoding handle karo — fallback to utf-8
                try:
                    subject = subject_raw.decode(encoding or "utf-8", errors="ignore")
                except (LookupError, UnicodeDecodeError):
                    subject = subject_raw.decode("utf-8", errors="ignore")
            else:
                subject = subject_raw or ""

            sender = msg.get("From", "")  # Sender ka email address

            # Email body extract karo
            body = ""
            if msg.is_multipart():
                # Multipart = text + HTML + attachments — sirf plain text chahiye
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        try:
                            payload = part.get_payload(decode=True)
                            if payload:
                                # Charset detect karo — fallback to utf-8
                                charset = part.get_content_charset() or "utf-8"
                                try:
                                    body = payload.decode(charset, errors="ignore")
                                except (LookupError, UnicodeDecodeError):
                                    body = payload.decode("utf-8", errors="ignore")
                        except Exception:
                            body = ""
                        break
            else:
                try:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        charset = msg.get_content_charset() or "utf-8"
                        try:
                            body = payload.decode(charset, errors="ignore")
                        except (LookupError, UnicodeDecodeError):
                            body = payload.decode("utf-8", errors="ignore")
                except Exception:
                    body = ""

            emails.append({
                "sender": sender,
                "subject": subject,
                "body": body[:1000]  # Token limit ke liye 1000 chars tak
            })

            # Email ko read mark karo — dobara process na ho
            mail.store(mid, "+FLAGS", "\\Seen")

        except Exception as e:
            # Koi bhi error aaye to us email ko skip karo — pipeline crash na ho
            print(f"[GMAIL] Skipping email due to error: {e}")
            continue

    mail.logout()
    return emails