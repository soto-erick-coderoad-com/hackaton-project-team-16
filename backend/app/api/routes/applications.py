"""Candidate application API routes - manages applications and prevents duplicates."""

from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import RequireRecruiter
from app.application.services.application_service import (
    ApplicationService,
    DuplicateApplicationError,
)
from app.infrastructure.database.session import get_db
from app.schemas.application import (
    CandidateApplicationCreate,
    CandidateApplicationResponse,
)

router = APIRouter(prefix="/applications", tags=["applications"])


def _get_service(session: AsyncSession = Depends(get_db)) -> ApplicationService:
    return ApplicationService(session)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_application(
    request: CandidateApplicationCreate,
    current_user: RequireRecruiter,
    service: ApplicationService = Depends(_get_service),
    session: AsyncSession = Depends(get_db),
) -> CandidateApplicationResponse:
    """Create a candidate application (recruiter/admin only).

    Returns 409 if the candidate already has an application for this role.
    """
    try:
        application = await service.create_application(
            candidate_email=request.candidate_email,
            canonical_role=request.canonical_role,
            job_id=request.job_id,
            company_id=request.company_id,
            seniority=request.seniority,
        )
        await session.commit()
        return CandidateApplicationResponse(
            id=application.id,
            candidate_id=application.candidate_id,
            candidate_email=application.candidate_email,
            interview_id=application.interview_id,
            job_id=application.job_id,
            company_id=application.company_id,
            canonical_role=application.canonical_role,
            seniority=application.seniority,
            status=application.status,
            cv_filename=application.cv_filename,
            created_at=application.created_at,
            updated_at=application.updated_at,
        )
    except DuplicateApplicationError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "DUPLICATE_APPLICATION",
                "message": str(e),
                "existing_application_id": str(e.existing_application_id) if e.existing_application_id else None,
            },
        )


@router.get("")
async def list_applications(
    current_user: RequireRecruiter,
    candidate_email: Optional[str] = None,
    service: ApplicationService = Depends(_get_service),
) -> list[CandidateApplicationResponse]:
    """List candidate applications (recruiter/admin only)."""
    applications = await service.list_applications(candidate_email=candidate_email)
    return [
        CandidateApplicationResponse(
            id=app.id,
            candidate_id=app.candidate_id,
            candidate_email=app.candidate_email,
            interview_id=app.interview_id,
            job_id=app.job_id,
            company_id=app.company_id,
            canonical_role=app.canonical_role,
            seniority=app.seniority,
            status=app.status,
            cv_filename=app.cv_filename,
            created_at=app.created_at,
            updated_at=app.updated_at,
        )
        for app in applications
    ]


@router.get("/{application_id}")
async def get_application(
    application_id: UUID,
    current_user: RequireRecruiter,
    service: ApplicationService = Depends(_get_service),
) -> CandidateApplicationResponse:
    """Get a specific application by ID (recruiter/admin only)."""
    app = await service.get_application(application_id)
    if app is None:
        raise HTTPException(status_code=404, detail="Application not found")
    return CandidateApplicationResponse(
        id=app.id,
        candidate_id=app.candidate_id,
        candidate_email=app.candidate_email,
        interview_id=app.interview_id,
        job_id=app.job_id,
        company_id=app.company_id,
        canonical_role=app.canonical_role,
        seniority=app.seniority,
        status=app.status,
        cv_filename=app.cv_filename,
        created_at=app.created_at,
        updated_at=app.updated_at,
    )
