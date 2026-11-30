from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Allowed status options for every job application
VALID_STATUSES = ["Applied", "Interview", "Rejected", "Offer"]


def utc_now():
    """Return current UTC time without timezone info for database defaults."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Application(db.Model):
    """Database model representing a single job application."""

    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Applied")
    applied_date = db.Column(db.Date, nullable=True)
    follow_up_date = db.Column(db.Date, nullable=True)
    job_link = db.Column(db.String(500), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    def __repr__(self):
        """Return a readable string representation for debugging."""
        return f"<Application {self.id}: {self.company} - {self.role}>"
