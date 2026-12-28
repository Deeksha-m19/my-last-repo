"""Sends mail through Brevo's HTTPS API (works where SMTP ports are blocked)."""
import json
import os
import threading
import urllib.request

SENDER = os.environ.get("MAIL_SENDER", "24ug1bycs841@bmsit.in")


def _deliver(to, subject, text):
    key = os.environ.get("BREVO_API_KEY")
    if not key:
        print("Email not sent: BREVO_API_KEY is not set.")
        return
    body = {"sender": {"name": "Health Watch", "email": SENDER},
            "to": [{"email": to}], "subject": subject, "textContent": text}
    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email", data=json.dumps(body).encode(),
        headers={"api-key": key, "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10).close()
    except Exception as e:
        print(f"Email not sent: {e}")


def send(to, subject, text):
    threading.Thread(target=_deliver, args=(to, subject, text), daemon=True).start()
