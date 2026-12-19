
import uuid
from datetime import datetime, timezone

from app import db


class OrganizationJoinRequest(db.Model):
    __tablename__ = "organization_join_requests"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=False
    )

    organization_id = db.Column(
        db.String(36),
        db.ForeignKey("organizations.id"),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    requested_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    reviewed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    reviewed_by = db.Column(
        db.String(36),
        db.ForeignKey("users.id"),
        nullable=True
    )

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "organization_id",
            name="unique_user_organization_request"
        ),
    )
