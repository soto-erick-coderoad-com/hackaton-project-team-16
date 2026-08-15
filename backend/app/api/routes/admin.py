"""Admin API routes - user management and system overview."""

from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import RequireAdmin
from app.core.auth import hash_password
from app.core.logging import get_logger
from app.domain.enums import UserRole
from app.infrastructure.database.models import InterviewModel, UserModel
from app.infrastructure.database.session import get_db

logger = get_logger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


# ---- Schemas ----


class CreateUserRequest(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole


class UpdateUserRequest(BaseModel):
    name: str | None = None
    role: UserRole | None = None
    is_active: bool | None = None


class UserListResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    is_active: bool
    created_at: str | None = None


class SystemStatsResponse(BaseModel):
    total_users: int
    total_interviews: int
    interviews_by_status: dict[str, int]
    users_by_role: dict[str, int]


# ---- Routes ----


@router.get("/users")
async def list_users(
    admin: RequireAdmin,
    session: AsyncSession = Depends(get_db),
    limit: int = 50,
    offset: int = 0,
) -> list[UserListResponse]:
    """List all users (admin only)."""
    stmt = select(UserModel).order_by(UserModel.created_at.desc()).limit(limit).offset(offset)
    result = await session.execute(stmt)
    users = result.scalars().all()

    return [
        UserListResponse(
            id=str(u.id),
            email=u.email,
            name=u.name,
            role=u.role,
            is_active=u.is_active,
            created_at=u.created_at.isoformat() if u.created_at else None,
        )
        for u in users
    ]


@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(
    request: CreateUserRequest,
    admin: RequireAdmin,
    session: AsyncSession = Depends(get_db),
) -> UserListResponse:
    """Create a new user (admin only)."""
    # Check uniqueness
    stmt = select(UserModel).where(UserModel.email == request.email)
    result = await session.execute(stmt)
    if result.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="Email already registered")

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

    logger.info("admin_created_user", user_id=str(user.id), role=request.role.value)

    return UserListResponse(
        id=str(user.id),
        email=user.email,
        name=user.name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at.isoformat() if user.created_at else None,
    )


@router.patch("/users/{user_id}")
async def update_user(
    user_id: UUID,
    request: UpdateUserRequest,
    admin: RequireAdmin,
    session: AsyncSession = Depends(get_db),
) -> UserListResponse:
    """Update a user's role or active status (admin only)."""
    stmt = select(UserModel).where(UserModel.id == user_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if request.name is not None:
        user.name = request.name
    if request.role is not None:
        user.role = request.role.value
    if request.is_active is not None:
        user.is_active = request.is_active

    await session.flush()
    await session.refresh(user)

    logger.info("admin_updated_user", user_id=str(user.id))

    return UserListResponse(
        id=str(user.id),
        email=user.email,
        name=user.name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at.isoformat() if user.created_at else None,
    )


@router.get("/stats")
async def get_system_stats(
    admin: RequireAdmin,
    session: AsyncSession = Depends(get_db),
) -> SystemStatsResponse:
    """Get system-wide statistics (admin only)."""
    # Total users
    user_count = await session.scalar(select(func.count(UserModel.id)))

    # Total interviews
    interview_count = await session.scalar(select(func.count(InterviewModel.id)))

    # Interviews by status
    status_stmt = select(
        InterviewModel.status, func.count(InterviewModel.id)
    ).group_by(InterviewModel.status)
    status_result = await session.execute(status_stmt)
    interviews_by_status = {row[0]: row[1] for row in status_result}

    # Users by role
    role_stmt = select(
        UserModel.role, func.count(UserModel.id)
    ).group_by(UserModel.role)
    role_result = await session.execute(role_stmt)
    users_by_role = {row[0]: row[1] for row in role_result}

    return SystemStatsResponse(
        total_users=user_count or 0,
        total_interviews=interview_count or 0,
        interviews_by_status=interviews_by_status,
        users_by_role=users_by_role,
    )


@router.get("/interviews")
async def list_all_interviews(
    admin: RequireAdmin,
    session: AsyncSession = Depends(get_db),
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """List all interviews with metadata (admin only)."""
    stmt = (
        select(InterviewModel)
        .order_by(InterviewModel.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await session.execute(stmt)
    interviews = result.scalars().all()

    return [
        {
            "id": str(i.id),
            "title": i.title,
            "status": i.status,
            "recruiter_id": str(i.recruiter_id) if i.recruiter_id else None,
            "candidate_id": str(i.candidate_id) if i.candidate_id else None,
            "created_at": i.created_at.isoformat() if i.created_at else None,
        }
        for i in interviews
    ]


# ---- AI Provider Configuration ----


@router.get("/ai-providers")
async def get_ai_provider_config(admin: RequireAdmin) -> dict[str, Any]:
    """Get current AI provider configuration (admin only).

    Never exposes API keys - only shows which providers are configured
    and the current routing.
    """
    from app.core.config import get_settings

    settings = get_settings()
    return {
        "default_provider": settings.default_llm_provider,
        "providers": {
            "gemini": {
                "configured": settings.has_gemini,
                "model": settings.gemini_model,
            },
            "openai": {
                "configured": settings.has_openai,
                "model": settings.openai_model,
            },
            "anthropic": {
                "configured": settings.has_anthropic,
                "model": settings.anthropic_model,
            },
        },
        "routing": {
            "task_routing": settings.task_routing_config,
            "fallback_enabled": settings.llm_fallback_enabled,
            "fallback_provider": settings.llm_fallback_provider,
            "max_retries": settings.llm_max_retries,
        },
    }
