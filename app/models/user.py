"""
The User database model.

This class describes the "users" table in PostgreSQL.
Each User object represents one row in that table.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# Only imported for type hints, to avoid a circular import with api_key.py
if TYPE_CHECKING:
    from app.models.api_key import ApiKey


class User(Base):
    # The actual table name in PostgreSQL
    __tablename__ = "users"

    # Primary key: a unique number for every user, generated automatically
    id: Mapped[int] = mapped_column(primary_key=True)

    # unique=True -> the database rejects two users with the same email
    # index=True  -> fast lookups by email (login searches by email)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)

    # We NEVER store the plain password, only its hash
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    # Lets us disable an account without deleting it
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # server_default=func.now() -> PostgreSQL fills in the current time on INSERT
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # RELATIONSHIP (Python side only, NOT a database column):
    # user.api_keys gives a list of this user's ApiKey objects.
    # cascade + passive_deletes -> when a user is deleted, let PostgreSQL's
    # ON DELETE CASCADE remove their keys (no orphan keys are left behind).
    api_keys: Mapped[list["ApiKey"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
