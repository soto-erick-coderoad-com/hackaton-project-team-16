"""Authentication API routes."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import CurrentUser, RequireAdmin, get_current_user
from app.core.auth import create_access_token, hash_password, verify_password
from app.core.logging import get_logger
from app.domain.enums import UserRole
from app.infrastructure.database.models import UserModel
from app.infrastructure.database.session import get_db

logger = get_logger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])


# ---- Request/Response Schemas ----


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class RegisterRequest(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole = UserRole.INTERVIEWED


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    is_active: bool


# ---- Routes ----


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate user and return JWT token."""
    stmt = select(UserModel).where(UserModel.email == request.email)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=UserRole(user.role),
    )

    return TokenResponse(
        access_token=token,
        user={
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "role": user.role,
        },
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Register a new user. In production, this may be admin-only."""
    # Check if email already exists
    stmt = select(UserModel).where(UserModel.email == request.email)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = UserModel(
        id=uuid.uuid4(),
        email=request.email,
        name=request.name,
        role=request.role.value,
        hashed_password=hash_password(request.password),
        is_active=True,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)

    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=request.role,
    )

    logger.info("user_registered", user_id=str(user.id), role=request.role.value)

    return TokenResponse(
        access_token=token,
        user={
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "role": user.role,
        },
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: CurrentUser = Depends(get_current_user),
) -> UserResponse:
    """Get current authenticated user profile."""
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        name=current_user.email,  # Will be replaced with actual name from DB
        role=current_user.role.value,
        is_active=current_user.is_active,
    )


@router.post("/seed-admin", status_code=status.HTTP_201_CREATED)
async def seed_admin(
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Create initial admin user if no users exist. Only works on empty DB."""
    stmt = select(UserModel).limit(1)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Users already exist. Seed is only for initial setup.",
        )

    admin = UserModel(
        id=uuid.uuid4(),
        email="admin@interviewai.com",
        name="Admin",
        role=UserRole.ADMIN.value,
        hashed_password=hash_password("admin123"),
        is_active=True,
    )
    session.add(admin)
    await session.flush()

    logger.info("admin_seeded", user_id=str(admin.id))
    return {"message": "Admin user created", "email": "admin@interviewai.com", "password": "admin123"}
