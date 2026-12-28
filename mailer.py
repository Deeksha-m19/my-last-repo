"""Send transactional mail over Brevo HTTPS, including on serverless deployments."""

import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)


def is_configured():
    return bool(os.environ.get("BREVO_API_KEY", "").strip() and
                os.environ.get("MAIL_SENDER", "").strip())


def send(to, subject, text):
    """Wait for the provider response before the serverless request ends."""
    key = os.environ.get("BREVO_API_KEY", "").strip()
    sender = os.environ.get("MAIL_SENDER", "").strip()
    if not is_configured():
        logger.warning("Email not sent: Brevo is not configured")
        return False

    # Public classroom deployment: restrict outbound mail to the user's
    # explicitly authorized test addresses to avoid sending unsolicited mail.
    allowed = {email.strip().lower() for email in
               os.environ.get("MAIL_ALLOWED_RECIPIENTS", "").split(",") if email.strip()}
    if os.environ.get("VERCEL") and str(to).strip().lower() not in allowed:
        logger.info("Email skipped: recipient is not an authorized demo address")
        return False

    body = {"sender": {"name": "Health Watch", "email": sender},
            "to": [{"email": to}], "subject": subject, "textContent": text}
    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(body).encode("utf-8"),
        headers={"api-key": key, "Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            logger.info("Brevo accepted a transactional email (HTTP %s)", response.status)
            return 200 <= response.status < 300
    except urllib.error.HTTPError as exc:
        logger.warning("Brevo rejected email (HTTP %s)", exc.code)
    except Exception:
        logger.warning("Email delivery request failed")
    return False
