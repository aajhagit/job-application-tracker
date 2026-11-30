import hmac
import os
from datetime import date, datetime
from dotenv import load_dotenv
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

from models import Application, VALID_STATUSES, db
from reminders import (
    get_due_applications,
    send_follow_up_reminders,
    send_test_reminder_email,
)

# Load environment variables from .env file when running locally
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def get_database_url():
    """Return the PostgreSQL URL from DATABASE_URL, or fall back to local SQLite."""
    database_url = os.getenv("DATABASE_URL", "").strip()

    if not database_url:
        # Vercel's deployment directory is read-only; /tmp is writable if DATABASE_URL isn't set yet
        if os.getenv("VERCEL"):
            return "sqlite:////tmp/applications.db"
        sqlite_path = os.path.join(BASE_DIR, "applications.db")
        return f"sqlite:///{sqlite_path}"

    # SQLAlchemy requires 'postgresql://' instead of the older 'postgres://' prefix
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    return database_url


app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
app.config["SQLALCHEMY_DATABASE_URI"] = get_database_url()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}

db.init_app(app)

# Automatically create database tables on startup if they do not exist yet
with app.app_context():
    db.create_all()


def parse_date_field(date_text, field_label):
    """Parse a YYYY-MM-DD string into a date object, returning (date_or_none, error_or_none)."""
    cleaned = (date_text or "").strip()
    if not cleaned:
        return None, None

    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
        return parsed, None
    except ValueError:
        return None, f"{field_label} must be a valid date (YYYY-MM-DD)."


def extract_form_data(form):
    """Validate and clean application form inputs, returning (cleaned_data, errors)."""
    company = form.get("company", "").strip()
    role = form.get("role", "").strip()
    status = form.get("status", "Applied").strip() or "Applied"
    applied_date_str = form.get("applied_date", "").strip()
    follow_up_date_str = form.get("follow_up_date", "").strip()
    job_link = form.get("job_link", "").strip()
    notes = form.get("notes", "").strip()

    errors = []

    if not company:
        errors.append("Company name is required.")
    if not role:
        errors.append("Job role is required.")
    if status not in VALID_STATUSES:
        errors.append("Please select a valid application status.")
    if job_link and not job_link.startswith(("http://", "https://")):
        errors.append("Job link must start with http:// or https://.")

    applied_date, applied_err = parse_date_field(applied_date_str, "Applied date")
    if applied_err:
        errors.append(applied_err)

    follow_up_date, follow_up_err = parse_date_field(follow_up_date_str, "Follow-up date")
    if follow_up_err:
        errors.append(follow_up_err)

    cleaned_data = {
        "company": company,
        "role": role,
        "status": status,
        "applied_date": applied_date,
        "follow_up_date": follow_up_date,
        "job_link": job_link or None,
        "notes": notes or None,
    }
    return cleaned_data, errors


def build_form_values(form=None, application=None):
    """Prepare string values to populate or re-populate the application form."""
    if form is not None:
        return {
            "company": form.get("company", ""),
            "role": form.get("role", ""),
            "status": form.get("status", "Applied"),
            "applied_date": form.get("applied_date", ""),
            "follow_up_date": form.get("follow_up_date", ""),
            "job_link": form.get("job_link", ""),
            "notes": form.get("notes", ""),
        }

    if application is not None:
        return {
            "company": application.company,
            "role": application.role,
            "status": application.status,
            "applied_date": application.applied_date.isoformat() if application.applied_date else "",
            "follow_up_date": application.follow_up_date.isoformat() if application.follow_up_date else "",
            "job_link": application.job_link or "",
            "notes": application.notes or "",
        }

    return {
        "company": "",
        "role": "",
        "status": "Applied",
        "applied_date": date.today().isoformat(),
        "follow_up_date": "",
        "job_link": "",
        "notes": "",
    }


@app.route("/")
def index():
    """Display job applications ordered newest-first, with optional company search and status filter."""
    search_query = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip()

    query = Application.query

    if search_query:
        query = query.filter(Application.company.ilike(f"%{search_query}%"))

    if status_filter in VALID_STATUSES:
        query = query.filter(Application.status == status_filter)
    else:
        status_filter = ""

    applications = query.order_by(
        Application.created_at.desc(),
        Application.id.desc(),
    ).all()

    return render_template(
        "index.html",
        applications=applications,
        statuses=VALID_STATUSES,
        search_query=search_query,
        status_filter=status_filter,
    )


@app.route("/dashboard")
def dashboard():
    """Show application summary counts by status and follow-ups due today or overdue."""
    today = date.today()
    all_applications = Application.query.all()

    counts = {status: 0 for status in VALID_STATUSES}
    for item in all_applications:
        if item.status in counts:
            counts[item.status] += 1

    due_follow_ups = get_due_applications(today)

    return render_template(
        "dashboard.html",
        total_count=len(all_applications),
        counts=counts,
        due_follow_ups=due_follow_ups,
        today=today,
    )


@app.route("/status/<int:app_id>", methods=["POST"])
def update_status(app_id):
    """Quickly update an application's status from the list table dropdown."""
    application = db.get_or_404(Application, app_id)
    new_status = request.form.get("status", "").strip()
    search_query = request.form.get("q", "").strip()
    status_filter = request.form.get("status_filter", "").strip()

    if new_status not in VALID_STATUSES:
        flash("Invalid status selected.", "error")
        return redirect(url_for("index", q=search_query or None, status=status_filter or None))

    application.status = new_status
    db.session.commit()
    flash(f"Updated {application.company} status to {new_status}.", "success")
    return redirect(url_for("index", q=search_query or None, status=status_filter or None))


@app.route("/add", methods=["GET", "POST"])
def add_application():
    """Show the add-application form and save a new application on submit."""
    if request.method == "POST":
        cleaned_data, errors = extract_form_data(request.form)
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template(
                "form.html",
                is_edit=False,
                statuses=VALID_STATUSES,
                form_values=build_form_values(form=request.form),
            ), 400

        new_app = Application(**cleaned_data)
        db.session.add(new_app)
        db.session.commit()
        flash(f"Added application for {new_app.role} at {new_app.company}.", "success")
        return redirect(url_for("index"))

    return render_template(
        "form.html",
        is_edit=False,
        statuses=VALID_STATUSES,
        form_values=build_form_values(),
    )


@app.route("/edit/<int:app_id>", methods=["GET", "POST"])
def edit_application(app_id):
    """Show the edit form for an application and save updates on submit."""
    application = db.get_or_404(Application, app_id)

    if request.method == "POST":
        cleaned_data, errors = extract_form_data(request.form)
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template(
                "form.html",
                is_edit=True,
                application=application,
                statuses=VALID_STATUSES,
                form_values=build_form_values(form=request.form),
            ), 400

        for field, value in cleaned_data.items():
            setattr(application, field, value)

        db.session.commit()
        flash(f"Updated application for {application.company}.", "success")
        return redirect(url_for("index"))

    return render_template(
        "form.html",
        is_edit=True,
        application=application,
        statuses=VALID_STATUSES,
        form_values=build_form_values(application=application),
    )


@app.route("/delete/<int:app_id>", methods=["POST"])
def delete_application(app_id):
    """Delete an application by ID and redirect back to the list page."""
    application = db.get_or_404(Application, app_id)
    company_name = application.company
    db.session.delete(application)
    db.session.commit()
    flash(f"Deleted application for {company_name}.", "success")
    return redirect(url_for("index"))


@app.route("/send-test-email", methods=["POST"])
def send_test_email():
    """Send a test email from the dashboard to verify Gmail SMTP settings."""
    try:
        send_test_reminder_email()
        flash("Test email sent! Check your inbox.", "success")
    except (ValueError, RuntimeError) as exc:
        flash(f"Could not send test email: {exc}", "error")

    return redirect(url_for("dashboard"))


@app.route("/api/cron/send-reminders", methods=["GET"])
def cron_send_reminders():
    """Run follow-up reminders when called by Vercel Cron with a valid CRON_SECRET."""
    cron_secret = os.getenv("CRON_SECRET", "").strip()
    if not cron_secret:
        return jsonify({"error": "CRON_SECRET environment variable is not set."}), 500

    auth_header = request.headers.get("Authorization", "")
    expected_header = f"Bearer {cron_secret}"

    if not hmac.compare_digest(auth_header, expected_header):
        return jsonify({"error": "Unauthorized"}), 401

    try:
        result = send_follow_up_reminders()
        return jsonify(
            {
                "ok": True,
                "reminders_sent": result["count"],
                "email_sent": result["sent"],
                "message": result["message"],
            }
        ), 200
    except (ValueError, RuntimeError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


if __name__ == "__main__":
    app.run(debug=True)
