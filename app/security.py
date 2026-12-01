"""
Security helper functions:
  - password hashing (Argon2id)
  - JWT access token creation and verification
  - API key generation and hashing (SHA-256)
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import settings

# A password hasher using the recommended algorithm (Argon2id) with
# safe default settings. We create it once and reuse it everywhere.
password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Turn a plain password into a secure, salted Argon2 hash."""
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return True if the plain password matches the stored hash."""
    return password_hasher.verify(plain_password, hashed_password)


def create_access_token(user_id: int) -> str:
    """Create a signed JWT that identifies the user and expires after a while."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)

    # The payload ("claims") stored inside the token. It is readable by anyone,
    # so it must NEVER contain secrets like passwords.
    payload = {
        "sub": str(user_id),  # "subject": who this token belongs to (must be a string)
        "iat": now,           # "issued at": when the token was created
        "exp": expire,        # "expires": after this time the token is rejected
    }

    # Sign the payload with our secret key. Anyone can read the token,
    # but only someone with the secret key can create a valid one.
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int | None:
    """
    Verify a JWT and return the user id stored in it.

    Returns None if the token is invalid for ANY reason:
    wrong signature (tampered/forged), expired, malformed, or missing claims.
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            # Only accept the algorithm WE chose. Never trust the token's own
            # "alg" header (blocks attacks like "alg": "none").
            algorithms=[settings.jwt_algorithm],
            # Reject tokens that don't contain these claims
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        # Covers: bad signature, expired token, malformed token, missing claims
        return None

    try:
        return int(payload["sub"])
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# API keys
# ---------------------------------------------------------------------------

# Every key starts with this, so humans (and secret scanners) can recognise it
API_KEY_PREFIX = "amk_"  # "API Metering Key"


def generate_api_key() -> str:
    """
    Create a new random API key, e.g. "amk_Xy7kP2_mQ9vLr4TzB8nWc1sHd6fJ0aEuYoKi3gV5xR".

    secrets.token_urlsafe(32) uses the operating system's cryptographically
    secure random generator: 32 random bytes = 256 bits, encoded with URL-safe
    characters only (A-Z a-z 0-9 - _). Never use the "random" module for this.
    """
    return API_KEY_PREFIX + secrets.token_urlsafe(32)


def hash_api_key(api_key: str) -> str:
    """
    Return the SHA-256 hash of an API key as 64 hex characters.

    Unlike passwords (Argon2, salted), API keys use a fast hash WITHOUT a salt:
    the key is already 256 random bits, so it can't be brute-forced, and the
    same key always gives the same hash, which lets us find a key by its hash.
    """
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()
