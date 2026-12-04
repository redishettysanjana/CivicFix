import uuid
from datetime import datetime, timezone

from app import db


class ComplaintAttachment(db.Model):
    __tablename__ = "complaint_attachments"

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

    uploaded_by = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=False
    )

    file_url = db.Column(db.String(500), nullable=False)

    attachment_type = db.Column(
        db.String(30),
        nullable=False
    )

    uploaded_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )