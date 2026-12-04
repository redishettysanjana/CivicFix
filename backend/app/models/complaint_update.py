import uuid
from datetime import datetime, timezone

from app import db


class ComplaintUpdate(db.Model):
    __tablename__ = "complaint_updates"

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

    updated_by = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=False
    )

    old_status = db.Column(db.String(40))

    new_status = db.Column(db.String(40), nullable=False)

    comment = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )