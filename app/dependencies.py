"""
Reusable FastAPI dependencies.

get_current_user: protects an endpoint with a JWT (logged-in person).

    def my_endpoint(current_user: User = Depends(get_current_user)):
        ...

get_current_api_key: protects an endpoint with an API key (a program).

    def my_endpoint(api_key: ApiKey = Depends(get_current_api_key)):
        ...
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.api_key import ApiKey
from app.models.user import User
from app.security import decode_access_token, hash_api_key

# HTTPBearer reads the "Authorization: Bearer <token>" header for us.
# auto_error=False -> if the header is missing, give us None instead of
# raising its own error, so we can return our own clear 401 message.
#
# We create TWO instances with different names. They read the same header,
# but the names let Swagger (/docs) show two separate "Authorize" boxes:
# one for your JWT and one for your API key.
bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="JWT",
    description="Login token from POST /api/auth/login (eyJ...)",
)
api_key_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="APIKey",
    description="API key from POST /api/keys (amk_...)",
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    # 1. Was a Bearer token sent at all?
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 2. Is the token genuine (signature) and still valid (expiry)?
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 3. Does the user still exist? (they could have been deleted)
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 4. Is the account still active? (it could have been disabled after login)
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    return user


def get_current_api_key(
    credentials: HTTPAuthorizationCredentials | None = Depends(api_key_scheme),
    db: Session = Depends(get_db),
) -> ApiKey:
    """
    Validate the API key sent as "Authorization: Bearer amk_..." and return it.

    The returned ApiKey also gives access to its owner via api_key.user.
    """
    # 1. Was a Bearer key sent at all?
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 2. Hash the incoming key the SAME way we hashed it when it was created.
    #    SHA-256 always gives the same output for the same input, so if this
    #    key is real, its hash is already stored in the api_keys table.
    key_hash = hash_api_key(credentials.credentials)

    # 3. Find the key by its hash (fast: key_hash has a unique index)
    api_key = db.scalars(select(ApiKey).where(ApiKey.key_hash == key_hash)).first()
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 4. Has the key been revoked?
    if not api_key.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 5. Identify the owner (the relationship from Phase 3) and check the account
    if not api_key.user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    return api_key
