"""Reusable authentication, role, and merchant ownership dependencies."""

from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Verify a bearer token and load its user from the shared database."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        claims = decode_access_token(token)
        user_id = UUID(claims["sub"])
        token_role = claims["role"]
    except (InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized

    user = db.get(User, user_id)
    if user is None or user.role != token_role:
        raise unauthorized

    # A deactivated merchant must lose access even if its token has not expired.
    if user.role == "merchant":
        if user.merchant_id is None or user.merchant is None or not user.merchant.is_active:
            raise unauthorized

    return user


def require_platform_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Allow a protected route only for platform administrators."""
    if current_user.role != "platform_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform Admin access is required.",
        )
    return current_user


def require_merchant(
    current_user: User = Depends(get_current_user),
) -> User:
    """Allow a protected route only for an active merchant user."""
    if current_user.role != "merchant" or current_user.merchant_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Merchant access is required.",
        )
    return current_user


def require_merchant_owns_record(
    current_user: User,
    record_merchant_id: UUID,
) -> None:
    """Hide a record from a merchant if the record belongs to someone else.

    Routes should also include the authenticated merchant ID in the database
    query. This check is a second ownership guard once a record is loaded.
    """
    merchant_user = require_merchant(current_user)
    if merchant_user.merchant_id != record_merchant_id:
        # Not found avoids confirming that another merchant's record exists.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Record not found.",
        )
