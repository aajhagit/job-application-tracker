from datetime import date

from email_utils import send_email
from models import Application


def get_due_applications(reference_date=None):
    """Return applications whose follow_up_date is today or overdue."""
    today = reference_date or date.today()
    return (
        Application.query.filter(
            Application.follow_up_date.isnot(None),
            Application.follow_up_date <= today,
        )
        .order_by(Application.follow_up_date.asc(), Application.company.asc())
        .all()
    )


def format_reminder_email(applications, today):
    """Build a readable subject and plain-text body summarizing due follow-ups."""
    count = len(applications)
    subject = f"Job Tracker Reminder: {count} follow-up{'s' if count != 1 else ''} due"

    lines = [
        f"Hi! You have {count} job application follow-up(s) due as of {today.isoformat()}:",
        "",
    ]

    for index, item in enumerate(applications, start=1):
        urgency = "OVERDUE" if item.follow_up_date < today else "DUE TODAY"
        lines.append(
            f"{index}. [{urgency}] {item.company} - {item.role} "
            f"(Status: {item.status}, Follow-up: {item.follow_up_date.isoformat()})"
        )
        if item.job_link:
            lines.append(f"   Link: {item.job_link}")
        if item.notes:
            lines.append(f"   Notes: {item.notes}")

    lines.append("")
    lines.append("Good luck with your follow-ups!")
    return subject, "\n".join(lines)


def send_follow_up_reminders():
    """Find due/overdue applications and send one summary reminder email."""
    today = date.today()
    due_apps = get_due_applications(today)

    if not due_apps:
        return {
            "sent": False,
            "count": 0,
            "message": "No follow-ups due today or overdue.",
        }

    subject, body = format_reminder_email(due_apps, today)
    send_email(subject, body)

    return {
        "sent": True,
        "count": len(due_apps),
        "message": f"Sent reminder email for {len(due_apps)} application(s).",
    }


def send_test_reminder_email():
    """Send a test email to verify Gmail SMTP settings are working."""
    today = date.today()
    due_count = len(get_due_applications(today))
    subject = "Job Application Tracker - Test Email"
    body = (
        "Your Gmail SMTP setup for Job Application Tracker is working!\n\n"
        f"Date: {today.isoformat()}\n"
        f"Current follow-ups due today or overdue: {due_count}\n"
    )
    send_email(subject, body)
