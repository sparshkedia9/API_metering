"""
Pydantic schemas for API keys.

Note: no schema has a "key_hash" field, so the hash can never be sent to a client.
Only ApiKeyCreatedResponse has the full "key", and it is used ONCE: at creation.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ApiKeyCreate(BaseModel):
    """Request body for POST /api/keys."""

    # str_strip_whitespace=True -> "  My key  " becomes "My key",
    # so a name made only of spaces fails the min_length check.
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)


class ApiKeyResponse(BaseModel):
    """API key metadata: what list / view / revoke return. Never the key itself."""

    # Allows building this schema from a SQLAlchemy ApiKey object
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    key_prefix: str
    is_active: bool
    created_at: datetime
    revoked_at: datetime | None  # null while the key is active


class ApiKeyCreatedResponse(ApiKeyResponse):
    """
    Returned ONLY by POST /api/keys.

    Inherits every field of ApiKeyResponse and adds the full key.
    This is the one and only time the user can see it.
    """

    key: str
