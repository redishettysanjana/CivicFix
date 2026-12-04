
import uuid

from app import db


class Department(db.Model):
    __tablename__ = "departments"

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

    name = db.Column(db.String(100), nullable=False)

    description = db.Column(db.String(255))
