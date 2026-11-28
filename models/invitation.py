# models.py

from datetime import datetime
from extensions import db


class RegistrationInvite(db.Model):

    __tablename__ = "registration_invites"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    email = db.Column(
        db.String(255),
        nullable=False,
        index=True
    )

    token_hash = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="user"
    )

    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )

    used_at = db.Column(
        db.DateTime,
        nullable=True
    )

    revoked_at = db.Column(
        db.DateTime,
        nullable=True
    )