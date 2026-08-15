"""Interview Configuration API routes - per-interview settings and policies."""

from __future__ import annotations

import uuid
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import RequireRecruiter
from app.infrastructure.database.models import (
    InterviewConfigurationModel,
    InterviewPolicyModel,
)
from app.infrastructure.database.session import get_db
from app.schemas.interview_config import (
    InterviewConfigurationCreate,
    InterviewConfigurationResponse,
    InterviewPolicyCreate,
    InterviewPolicyResponse,
)

router = APIRouter(prefix="/interview-config", tags=["interview-config"])


# =========================================================================
# Per-Interview Configuration
# =========================================================================


@router.get("/{interview_id}")
async def get_configuration(
    interview_id: UUID,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> InterviewConfigurationResponse:
    """Get interview configuration (recruiter/admin only)."""
    stmt = select(InterviewConfigurationModel).where(
        InterviewConfigurationModel.interview_id == interview_id
    )
    result = await session.execute(stmt)
    config = result.scalar_one_or_none()
    if config is None:
        raise HTTPException(status_code=404, detail="Configuration not found for this interview")
    return InterviewConfigurationResponse(
        id=config.id,
        interview_id=config.interview_id,
        total_questions=config.total_questions,
        jd_question_percentage=config.jd_question_percentage,
        cv_question_percentage=config.cv_question_percentage,
        show_question_text=config.show_question_text,
        voice_gender=config.voice_gender,
        allow_candidate_voice_selection=config.allow_candidate_voice_selection,
        categories_config=config.categories_config,
        use_mandatory_questions=config.use_mandatory_questions,
        reuse_approved_questions=config.reuse_approved_questions,
        generate_only_when_needed=config.generate_only_when_needed,
        minimum_match_percentage=config.minimum_match_percentage,
    )


@router.put("/{interview_id}")
async def upsert_configuration(
    interview_id: UUID,
    request: InterviewConfigurationCreate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> InterviewConfigurationResponse:
    """Create or update interview configuration (recruiter/admin only)."""
    stmt = select(InterviewConfigurationModel).where(
        InterviewConfigurationModel.interview_id == interview_id
    )
    result = await session.execute(stmt)
    config = result.scalar_one_or_none()

    if config is None:
        config = InterviewConfigurationModel(
            id=uuid.uuid4(),
            interview_id=interview_id,
        )
        session.add(config)

    # Update all fields
    config.total_questions = request.total_questions
    config.jd_question_percentage = request.jd_question_percentage
    config.cv_question_percentage = request.cv_question_percentage
    config.show_question_text = request.show_question_text
    config.voice_gender = request.voice_gender
    config.allow_candidate_voice_selection = request.allow_candidate_voice_selection
    config.categories_config = request.categories_config
    config.use_mandatory_questions = request.use_mandatory_questions
    config.reuse_approved_questions = request.reuse_approved_questions
    config.generate_only_when_needed = request.generate_only_when_needed
    config.minimum_match_percentage = request.minimum_match_percentage

    await session.commit()
    await session.refresh(config)

    # Also store in interview_plan for the enhanced planner to access
    from app.infrastructure.database.models import InterviewModel
    interview_stmt = select(InterviewModel).where(InterviewModel.id == interview_id)
    interview_result = await session.execute(interview_stmt)
    interview = interview_result.scalar_one_or_none()
    if interview:
        plan_data = interview.interview_plan or {}
        plan_data["_configuration"] = {
            "total_questions": config.total_questions,
            "jd_question_percentage": config.jd_question_percentage,
            "cv_question_percentage": config.cv_question_percentage,
            "show_question_text": config.show_question_text,
            "voice_gender": config.voice_gender,
            "allow_candidate_voice_selection": config.allow_candidate_voice_selection,
            "categories_config": config.categories_config,
            "use_mandatory_questions": config.use_mandatory_questions,
            "reuse_approved_questions": config.reuse_approved_questions,
            "generate_only_when_needed": config.generate_only_when_needed,
            "minimum_match_percentage": config.minimum_match_percentage,
        }
        plan_data["_num_questions"] = config.total_questions
        interview.interview_plan = plan_data
        await session.commit()

    return InterviewConfigurationResponse(
        id=config.id,
        interview_id=config.interview_id,
        total_questions=config.total_questions,
        jd_question_percentage=config.jd_question_percentage,
        cv_question_percentage=config.cv_question_percentage,
        show_question_text=config.show_question_text,
        voice_gender=config.voice_gender,
        allow_candidate_voice_selection=config.allow_candidate_voice_selection,
        categories_config=config.categories_config,
        use_mandatory_questions=config.use_mandatory_questions,
        reuse_approved_questions=config.reuse_approved_questions,
        generate_only_when_needed=config.generate_only_when_needed,
        minimum_match_percentage=config.minimum_match_percentage,
    )


# =========================================================================
# Interview Policies (profile-level templates)
# =========================================================================


@router.get("/policies/list")
async def list_policies(
    current_user: RequireRecruiter,
    profile: Optional[str] = None,
    seniority: Optional[str] = None,
    session: AsyncSession = Depends(get_db),
) -> list[InterviewPolicyResponse]:
    """List interview policies (recruiter/admin only)."""
    stmt = select(InterviewPolicyModel).where(InterviewPolicyModel.active == True)
    if profile:
        stmt = stmt.where(InterviewPolicyModel.profile == profile)
    if seniority:
        stmt = stmt.where(InterviewPolicyModel.seniority == seniority)
    stmt = stmt.order_by(InterviewPolicyModel.profile, InterviewPolicyModel.seniority)
    result = await session.execute(stmt)
    policies = result.scalars().all()
    return [
        InterviewPolicyResponse(
            id=p.id, profile=p.profile, seniority=p.seniority,
            categories_config=p.categories_config,
            total_questions=p.total_questions,
            jd_question_percentage=p.jd_question_percentage,
            cv_question_percentage=p.cv_question_percentage,
            active=p.active,
        )
        for p in policies
    ]


@router.post("/policies", status_code=status.HTTP_201_CREATED)
async def create_policy(
    request: InterviewPolicyCreate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> InterviewPolicyResponse:
    """Create an interview policy (recruiter/admin only)."""
    policy = InterviewPolicyModel(
        id=uuid.uuid4(),
        profile=request.profile,
        seniority=request.seniority,
        categories_config=request.categories_config,
        total_questions=request.total_questions,
        jd_question_percentage=request.jd_question_percentage,
        cv_question_percentage=request.cv_question_percentage,
        created_by=current_user.id,
    )
    session.add(policy)
    await session.commit()
    await session.refresh(policy)
    return InterviewPolicyResponse(
        id=policy.id, profile=policy.profile, seniority=policy.seniority,
        categories_config=policy.categories_config,
        total_questions=policy.total_questions,
        jd_question_percentage=policy.jd_question_percentage,
        cv_question_percentage=policy.cv_question_percentage,
        active=policy.active,
    )
