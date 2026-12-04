import uuid
from datetime import datetime, timezone

from app import db


class Feedback(db.Model):
    __tablename__ = "feedback"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    complaint_id = db.Column(
        db.String(36),
        db.ForeignKey("complaints.id"),
        nullable=False,
        unique=True
    )

    submitted_by = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=False
    )

    rating = db.Column(db.Integer, nullable=False)

    comment = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )