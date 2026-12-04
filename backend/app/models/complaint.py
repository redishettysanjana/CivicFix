
import uuid
from datetime import datetime, timezone

from app import db


class Complaint(db.Model):
    __tablename__ = "complaints"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    organization_id = db.Column(
        db.String(36),
        db.ForeignKey("organizations.id"),
        nullable=False
    )

    reported_by = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=False
    )

    department_id = db.Column(
        db.String(36),
        db.ForeignKey("departments.id"),
        nullable=True
    )

    title = db.Column(db.String(200), nullable=False)

    description = db.Column(db.Text, nullable=False)

    category = db.Column(db.String(100), nullable=False)

    priority = db.Column(
        db.String(20),
        default="medium",
        nullable=False
    )

    status = db.Column(
        db.String(40),
        default="submitted",
        nullable=False
    )

    latitude = db.Column(db.Float, nullable=True)

    longitude = db.Column(db.Float, nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
