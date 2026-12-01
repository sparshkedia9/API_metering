"""
API key management endpoints. All of them require a logged-in user (JWT).

    POST   /api/keys            -> create a key (full key returned ONCE)
    GET    /api/keys            -> list my keys
    GET    /api/keys/{key_id}   -> view one of my keys
    DELETE /api/keys/{key_id}   -> revoke one of my keys
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.api_key import ApiKey
from app.models.user import User
from app.schemas.api_key import ApiKeyCreate, ApiKeyCreatedResponse, ApiKeyResponse
from app.security import generate_api_key, hash_api_key

# prefix="/keys" + the "/api" prefix added in main.py -> "/api/keys"
router = APIRouter(prefix="/keys", tags=["API Keys"])


def get_owned_key(key_id: int, current_user: User, db: Session) -> ApiKey:
    """
    Load an API key and make sure it belongs to the current user.

    Used by the "view" and "revoke" endpoints so the ownership rule is
    written once, in one place:
      - key doesn't exist          -> 404 Not Found
      - key belongs to another user -> 403 Forbidden
    """
    api_key = db.get(ApiKey, key_id)

    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found",
        )

    if api_key.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this API key",
        )

    return api_key


@router.post(
    "",  # "" -> the URL is exactly /api/keys (no trailing slash)
    response_model=ApiKeyCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_api_key(
    key_in: ApiKeyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # 1. Generate the full key. It only exists in memory during this request.
    raw_key = generate_api_key()

    # 2. Store ONLY the hash and a short display prefix, never the full key
    api_key = ApiKey(
        user_id=current_user.id,
        name=key_in.name,
        key_prefix=raw_key[:12],
        key_hash=hash_api_key(raw_key),
    )
    db.add(api_key)
    db.commit()
    db.refresh(api_key)  # load id and created_at, which PostgreSQL generated

    # 3. Return the metadata PLUS the full key. This is the only time the
    #    user will ever see it: after this response we no longer have it.
    return ApiKeyCreatedResponse(
        id=api_key.id,
        name=api_key.name,
        key_prefix=api_key.key_prefix,
        is_active=api_key.is_active,
        created_at=api_key.created_at,
        revoked_at=api_key.revoked_at,
        key=raw_key,
    )


@router.get("", response_model=list[ApiKeyResponse])
def list_api_keys(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Only the current user's keys (active AND revoked), newest first
    query = (
        select(ApiKey)
        .where(ApiKey.user_id == current_user.id)
        .order_by(ApiKey.id.desc())
    )
    return db.scalars(query).all()


@router.get("/{key_id}", response_model=ApiKeyResponse)
def get_api_key(
    key_id: int,  # path parameter: the number in /api/keys/{key_id}
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_owned_key(key_id, current_user, db)


@router.delete("/{key_id}", response_model=ApiKeyResponse)
def revoke_api_key(
    key_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    api_key = get_owned_key(key_id, current_user, db)

    # Soft delete: keep the row (for history), just mark it as revoked.
    # If it's already revoked, change nothing -> the request is idempotent.
    if api_key.is_active:
        api_key.is_active = False
        api_key.revoked_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(api_key)

    return api_key
