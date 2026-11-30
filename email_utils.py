import os
import smtplib
from email.message import EmailMessage

GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = 465


def get_email_credentials():
    """Read Gmail address and App Password from environment variables."""
    email_address = os.getenv("EMAIL_ADDRESS", "").strip()
    app_password = os.getenv("EMAIL_APP_PASSWORD", "").strip()

    if not email_address or not app_password:
        raise ValueError(
            "Missing EMAIL_ADDRESS or EMAIL_APP_PASSWORD environment variable."
        )

    return email_address, app_password


def send_email(subject, body, to_email=None):
    """Send a plain-text email using Gmail SMTP and an App Password."""
    email_address, app_password = get_email_credentials()
    recipient = (to_email or email_address).strip()

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = email_address
    message["To"] = recipient
    message.set_content(body)

    try:
        with smtplib.SMTP_SSL(GMAIL_SMTP_HOST, GMAIL_SMTP_PORT, timeout=15) as server:
            server.login(email_address, app_password)
            server.send_message(message)
    except smtplib.SMTPAuthenticationError as exc:
        raise RuntimeError(
            "Gmail authentication failed. Check EMAIL_ADDRESS and EMAIL_APP_PASSWORD."
        ) from exc
    except (smtplib.SMTPException, OSError) as exc:
        raise RuntimeError(f"Failed to send email: {exc}") from exc
