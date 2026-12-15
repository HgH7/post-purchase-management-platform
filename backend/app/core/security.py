"""Password hashing and JWT helpers used by the authentication routes."""

import os
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import jwt
from pwdlib import PasswordHash


password_hasher = PasswordHash.recommended()
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30


def get_password_hash(password: str) -> str:
    """Turn a password into a one-way hash before saving it."""
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against the hash saved for a user."""
    return password_hasher.verify(password, password_hash)


def get_jwt_secret() -> str:
    """Read the signing key from the environment instead of source code."""
    secret = os.getenv("JWT_SECRET_KEY", "").strip()
    if not secret:
        raise RuntimeError("Set JWT_SECRET_KEY before using authentication.")
    if len(secret) < 32:
        raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters.")
    return secret


def create_access_token(
    user_id: UUID,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed token with the user's ID, role, and expiry."""
    expires_at = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_MINUTES)
    )
    payload = {"sub": str(user_id), "role": role, "exp": expires_at}
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Verify the token signature and expiry, then return its claims."""
    return jwt.decode(
        token,
        get_jwt_secret(),
        algorithms=[JWT_ALGORITHM],
        options={"require": ["sub", "exp"]},
    )
