"""Email notification via SendGrid or Mailgun."""
from __future__ import annotations

from app.config import SENDGRID_API_KEY, MAILGUN_API_KEY, MAILGUN_DOMAIN, EMAIL_FROM


def send_email(to: str, subject: str, body: str) -> bool:
    """Send email. Tries SendGrid first, then Mailgun. Returns True on success."""
    if not to or "@" not in to:
        return False
    if SENDGRID_API_KEY:
        return _send_sendgrid(to, subject, body)
    if MAILGUN_API_KEY and MAILGUN_DOMAIN:
        return _send_mailgun(to, subject, body)
    return False


def _send_sendgrid(to: str, subject: str, body: str) -> bool:
    try:
        import httpx
        r = httpx.post(
            "https://api.sendgrid.com/v3/mail/send",
            headers={"Authorization": f"Bearer {SENDGRID_API_KEY}", "Content-Type": "application/json"},
            json={
                "personalizations": [{"to": [{"email": to}]}],
                "from": {"email": EMAIL_FROM, "name": "Research Assistant"},
                "subject": subject,
                "content": [{"type": "text/plain", "value": body}],
            },
            timeout=10,
        )
        return r.status_code in (200, 202)
    except Exception:
        return False


def _send_mailgun(to: str, subject: str, body: str) -> bool:
    try:
        import httpx
        r = httpx.post(
            f"https://api.mailgun.net/v3/{MAILGUN_DOMAIN}/messages",
            auth=("api", MAILGUN_API_KEY),
            data={"from": f"Research Assistant <{EMAIL_FROM}>", "to": to, "subject": subject, "text": body},
            timeout=10,
        )
        return r.status_code == 200
    except Exception:
        return False


def notify_report_ready(email: str, topic: str, report: str, local_path: str | None = None) -> bool:
    """Send notification that a report is ready."""
    subject = f"Research report ready: {topic[:60]}"
    body = f"Your research report on \"{topic}\" is ready.\n\n"
    body += "Summary:\n"
    body += report[:1500] + ("..." if len(report) > 1500 else "")
    body += "\n\n---\n"
    if local_path:
        body += f"\nSaved locally: {local_path}\n"
    return send_email(email, subject, body)
