"""
The ApiKey database model.

This class describes the "api_keys" table in PostgreSQL.
Each ApiKey row belongs to exactly one User (one user -> many API keys).

Security: we NEVER store the full API key, only its SHA-256 hash.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# Only imported for type hints (editor autocomplete). This avoids a
# "circular import", because user.py also refers to ApiKey.
if TYPE_CHECKING:
    from app.models.user import User


class ApiKey(Base):
    __tablename__ = "api_keys"

    id: Mapped[int] = mapped_column(primary_key=True)

    # FOREIGN KEY: points to users.id, so every key must belong to a real user.
    # ondelete="CASCADE" -> if the user is deleted, PostgreSQL deletes their keys too.
    # index=True -> fast "give me all keys of user X" queries.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )

    # A label chosen by the user, e.g. "Production server"
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # First 12 characters of the key (e.g. "amk_Xy7kP2_m").
    # Safe to show in the dashboard so users can tell their keys apart.
    key_prefix: Mapped[str] = mapped_column(String(12), nullable=False)

    # SHA-256 hash of the full key: always 64 hex characters.
    # unique + index -> in Phase 4 we will find a key by its hash in one fast lookup.
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    # False once the key has been revoked
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Empty (NULL) while the key is active; set to the time it was revoked
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # RELATIONSHIP (Python side only, not a column):
    # lets us write api_key.user to get the owner.
    # back_populates links it to User.api_keys (the other direction).
    user: Mapped["User"] = relationship(back_populates="api_keys")
