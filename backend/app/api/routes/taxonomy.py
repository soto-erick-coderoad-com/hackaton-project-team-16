"""Taxonomy API routes - manage skills, technologies, roles, and acronyms."""

from __future__ import annotations

import uuid
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import RequireRecruiter
from app.infrastructure.database.models import (
    TaxonomyAcronymModel,
    TaxonomyRoleModel,
    TaxonomySkillModel,
    TaxonomyTechnologyModel,
)
from app.infrastructure.database.session import get_db
from app.schemas.taxonomy import (
    TaxonomyAcronymCreate,
    TaxonomyAcronymResponse,
    TaxonomyAcronymUpdate,
    TaxonomyRoleCreate,
    TaxonomyRoleResponse,
    TaxonomyRoleUpdate,
    TaxonomySkillCreate,
    TaxonomySkillResponse,
    TaxonomySkillUpdate,
    TaxonomyTechnologyCreate,
    TaxonomyTechnologyResponse,
    TaxonomyTechnologyUpdate,
)

router = APIRouter(prefix="/taxonomy", tags=["taxonomy"])


# =========================================================================
# Skills
# =========================================================================


@router.get("/skills")
async def list_skills(
    current_user: RequireRecruiter,
    active_only: bool = True,
    session: AsyncSession = Depends(get_db),
) -> list[TaxonomySkillResponse]:
    """List all taxonomy skills."""
    stmt = select(TaxonomySkillModel).order_by(TaxonomySkillModel.canonical_name)
    if active_only:
        stmt = stmt.where(TaxonomySkillModel.active == True)
    result = await session.execute(stmt)
    skills = result.scalars().all()
    return [
        TaxonomySkillResponse(
            id=s.id, canonical_name=s.canonical_name,
            synonyms=s.synonyms, category=s.category,
            active=s.active, created_at=s.created_at,
        )
        for s in skills
    ]


@router.post("/skills", status_code=status.HTTP_201_CREATED)
async def create_skill(
    request: TaxonomySkillCreate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> TaxonomySkillResponse:
    """Create a new taxonomy skill."""
    skill = TaxonomySkillModel(
        id=uuid.uuid4(),
        canonical_name=request.canonical_name,
        synonyms=request.synonyms,
        category=request.category,
    )
    session.add(skill)
    await session.commit()
    await session.refresh(skill)
    return TaxonomySkillResponse(
        id=skill.id, canonical_name=skill.canonical_name,
        synonyms=skill.synonyms, category=skill.category,
        active=skill.active, created_at=skill.created_at,
    )


@router.patch("/skills/{skill_id}")
async def update_skill(
    skill_id: UUID,
    request: TaxonomySkillUpdate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> TaxonomySkillResponse:
    """Update a taxonomy skill."""
    stmt = select(TaxonomySkillModel).where(TaxonomySkillModel.id == skill_id)
    result = await session.execute(stmt)
    skill = result.scalar_one_or_none()
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found")

    update_data = request.model_dump(exclude_unset=True, exclude_none=True)
    for key, value in update_data.items():
        setattr(skill, key, value)
    await session.commit()
    await session.refresh(skill)
    return TaxonomySkillResponse(
        id=skill.id, canonical_name=skill.canonical_name,
        synonyms=skill.synonyms, category=skill.category,
        active=skill.active, created_at=skill.created_at,
    )


# =========================================================================
# Technologies
# =========================================================================


@router.get("/technologies")
async def list_technologies(
    current_user: RequireRecruiter,
    active_only: bool = True,
    session: AsyncSession = Depends(get_db),
) -> list[TaxonomyTechnologyResponse]:
    """List all taxonomy technologies."""
    stmt = select(TaxonomyTechnologyModel).order_by(TaxonomyTechnologyModel.canonical_name)
    if active_only:
        stmt = stmt.where(TaxonomyTechnologyModel.active == True)
    result = await session.execute(stmt)
    techs = result.scalars().all()
    return [
        TaxonomyTechnologyResponse(
            id=t.id, canonical_name=t.canonical_name,
            synonyms=t.synonyms, related_skills=t.related_skills,
            category=t.category, active=t.active, created_at=t.created_at,
        )
        for t in techs
    ]


@router.post("/technologies", status_code=status.HTTP_201_CREATED)
async def create_technology(
    request: TaxonomyTechnologyCreate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> TaxonomyTechnologyResponse:
    """Create a new taxonomy technology."""
    tech = TaxonomyTechnologyModel(
        id=uuid.uuid4(),
        canonical_name=request.canonical_name,
        synonyms=request.synonyms,
        related_skills=request.related_skills,
        category=request.category,
    )
    session.add(tech)
    await session.commit()
    await session.refresh(tech)
    return TaxonomyTechnologyResponse(
        id=tech.id, canonical_name=tech.canonical_name,
        synonyms=tech.synonyms, related_skills=tech.related_skills,
        category=tech.category, active=tech.active, created_at=tech.created_at,
    )


@router.patch("/technologies/{tech_id}")
async def update_technology(
    tech_id: UUID,
    request: TaxonomyTechnologyUpdate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> TaxonomyTechnologyResponse:
    """Update a taxonomy technology."""
    stmt = select(TaxonomyTechnologyModel).where(TaxonomyTechnologyModel.id == tech_id)
    result = await session.execute(stmt)
    tech = result.scalar_one_or_none()
    if tech is None:
        raise HTTPException(status_code=404, detail="Technology not found")

    update_data = request.model_dump(exclude_unset=True, exclude_none=True)
    for key, value in update_data.items():
        setattr(tech, key, value)
    await session.commit()
    await session.refresh(tech)
    return TaxonomyTechnologyResponse(
        id=tech.id, canonical_name=tech.canonical_name,
        synonyms=tech.synonyms, related_skills=tech.related_skills,
        category=tech.category, active=tech.active, created_at=tech.created_at,
    )


# =========================================================================
# Roles
# =========================================================================


@router.get("/roles")
async def list_roles(
    current_user: RequireRecruiter,
    active_only: bool = True,
    session: AsyncSession = Depends(get_db),
) -> list[TaxonomyRoleResponse]:
    """List all taxonomy roles."""
    stmt = select(TaxonomyRoleModel).order_by(TaxonomyRoleModel.canonical_name)
    if active_only:
        stmt = stmt.where(TaxonomyRoleModel.active == True)
    result = await session.execute(stmt)
    roles = result.scalars().all()
    return [
        TaxonomyRoleResponse(
            id=r.id, canonical_name=r.canonical_name,
            synonyms=r.synonyms, job_family=r.job_family,
            seniority_levels=r.seniority_levels, active=r.active,
            created_at=r.created_at,
        )
        for r in roles
    ]


@router.post("/roles", status_code=status.HTTP_201_CREATED)
async def create_role(
    request: TaxonomyRoleCreate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> TaxonomyRoleResponse:
    """Create a new taxonomy role."""
    role = TaxonomyRoleModel(
        id=uuid.uuid4(),
        canonical_name=request.canonical_name,
        synonyms=request.synonyms,
        job_family=request.job_family,
        seniority_levels=request.seniority_levels,
    )
    session.add(role)
    await session.commit()
    await session.refresh(role)
    return TaxonomyRoleResponse(
        id=role.id, canonical_name=role.canonical_name,
        synonyms=role.synonyms, job_family=role.job_family,
        seniority_levels=role.seniority_levels, active=role.active,
        created_at=role.created_at,
    )


@router.patch("/roles/{role_id}")
async def update_role(
    role_id: UUID,
    request: TaxonomyRoleUpdate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> TaxonomyRoleResponse:
    """Update a taxonomy role."""
    stmt = select(TaxonomyRoleModel).where(TaxonomyRoleModel.id == role_id)
    result = await session.execute(stmt)
    role = result.scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")

    update_data = request.model_dump(exclude_unset=True, exclude_none=True)
    for key, value in update_data.items():
        setattr(role, key, value)
    await session.commit()
    await session.refresh(role)
    return TaxonomyRoleResponse(
        id=role.id, canonical_name=role.canonical_name,
        synonyms=role.synonyms, job_family=role.job_family,
        seniority_levels=role.seniority_levels, active=role.active,
        created_at=role.created_at,
    )


# =========================================================================
# Acronyms
# =========================================================================


@router.get("/acronyms")
async def list_acronyms(
    current_user: RequireRecruiter,
    active_only: bool = True,
    session: AsyncSession = Depends(get_db),
) -> list[TaxonomyAcronymResponse]:
    """List all taxonomy acronyms."""
    stmt = select(TaxonomyAcronymModel).order_by(TaxonomyAcronymModel.acronym)
    if active_only:
        stmt = stmt.where(TaxonomyAcronymModel.active == True)
    result = await session.execute(stmt)
    acronyms = result.scalars().all()
    return [
        TaxonomyAcronymResponse(
            id=a.id, acronym=a.acronym, expansion=a.expansion,
            synonyms=a.synonyms, related_technologies=a.related_technologies,
            related_skills=a.related_skills, active=a.active,
            created_at=a.created_at,
        )
        for a in acronyms
    ]


@router.post("/acronyms", status_code=status.HTTP_201_CREATED)
async def create_acronym(
    request: TaxonomyAcronymCreate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> TaxonomyAcronymResponse:
    """Create a new taxonomy acronym."""
    acronym = TaxonomyAcronymModel(
        id=uuid.uuid4(),
        acronym=request.acronym,
        expansion=request.expansion,
        synonyms=request.synonyms,
        related_technologies=request.related_technologies,
        related_skills=request.related_skills,
    )
    session.add(acronym)
    await session.commit()
    await session.refresh(acronym)
    return TaxonomyAcronymResponse(
        id=acronym.id, acronym=acronym.acronym, expansion=acronym.expansion,
        synonyms=acronym.synonyms, related_technologies=acronym.related_technologies,
        related_skills=acronym.related_skills, active=acronym.active,
        created_at=acronym.created_at,
    )


@router.patch("/acronyms/{acronym_id}")
async def update_acronym(
    acronym_id: UUID,
    request: TaxonomyAcronymUpdate,
    current_user: RequireRecruiter,
    session: AsyncSession = Depends(get_db),
) -> TaxonomyAcronymResponse:
    """Update a taxonomy acronym."""
    stmt = select(TaxonomyAcronymModel).where(TaxonomyAcronymModel.id == acronym_id)
    result = await session.execute(stmt)
    acronym = result.scalar_one_or_none()
    if acronym is None:
        raise HTTPException(status_code=404, detail="Acronym not found")

    update_data = request.model_dump(exclude_unset=True, exclude_none=True)
    for key, value in update_data.items():
        setattr(acronym, key, value)
    await session.commit()
    await session.refresh(acronym)
    return TaxonomyAcronymResponse(
        id=acronym.id, acronym=acronym.acronym, expansion=acronym.expansion,
        synonyms=acronym.synonyms, related_technologies=acronym.related_technologies,
        related_skills=acronym.related_skills, active=acronym.active,
        created_at=acronym.created_at,
    )
