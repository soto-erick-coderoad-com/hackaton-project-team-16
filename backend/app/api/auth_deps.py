"""Authentication and authorization dependencies for API routes."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import decode_access_token
from app.core.logging import get_logger
from app.domain.enums import UserRole
from app.infrastructure.database.models import UserModel
from app.infrastructure.database.session import get_db

logger = get_logger(__name__)

security_scheme = HTTPBearer(auto_error=False)


class CurrentUser:
    """Represents the authenticated user context."""

    def __init__(self, id: UUID, email: str, role: UserRole, is_active: bool = True):
        self.id = id
        self.email = email
        self.role = role
        self.is_active = is_active

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def is_recruiter(self) -> bool:
        return self.role == UserRole.RECRUITER

    @property
    def is_candidate(self) -> bool:
        return self.role == UserRole.INTERVIEWED


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security_scheme)],
    session: AsyncSession = Depends(get_db),
) -> CurrentUser:
    """Extract and validate the current user from the JWT token.

    Raises HTTPException 401 if not authenticated.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = UUID(payload["sub"])
    email = payload["email"]
    role = UserRole(payload["role"])

    # Verify user still exists and is active
    stmt = select(UserModel).where(UserModel.id == user_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    return CurrentUser(id=user_id, email=email, role=role, is_active=user.is_active)


async def get_optional_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security_scheme)],
    session: AsyncSession = Depends(get_db),
) -> CurrentUser | None:
    """Optionally extract user — returns None if no token provided."""
    if credentials is None:
        return None
    try:
        return await get_current_user(credentials, session)
    except HTTPException:
        return None


def require_role(*roles: UserRole):
    """Dependency factory that enforces one or more allowed roles."""

    async def _check_role(
        current_user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {[r.value for r in roles]}",
            )
        return current_user

    return _check_role


# Convenience typed dependencies
RequireAdmin = Annotated[CurrentUser, Depends(require_role(UserRole.ADMIN))]
RequireRecruiter = Annotated[CurrentUser, Depends(require_role(UserRole.ADMIN, UserRole.RECRUITER))]
RequireCandidate = Annotated[CurrentUser, Depends(require_role(UserRole.INTERVIEWED))]
RequireAnyAuth = Annotated[CurrentUser, Depends(get_current_user)]
