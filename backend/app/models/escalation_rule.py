import uuid
from datetime import datetime, timezone

from app import db


class EscalationRule(db.Model):
    __tablename__ = "escalation_rules"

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

    department_id = db.Column(
        db.String(36),
        db.ForeignKey("departments.id"),
        nullable=True
    )

    priority = db.Column(db.String(20), nullable=False)

    deadline_hours = db.Column(db.Integer, nullable=False)

    is_active = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )