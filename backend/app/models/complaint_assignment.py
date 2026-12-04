import uuid
from datetime import datetime, timezone

from app import db


class ComplaintAssignment(db.Model):
    __tablename__ = "complaint_assignments"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    complaint_id = db.Column(
        db.String(36),
        db.ForeignKey("complaints.id"),
        nullable=False
    )

    officer_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=False
    )

    assigned_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    assigned_by = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=False
    )