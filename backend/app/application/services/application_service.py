"""Application service - manages candidate applications and duplicate prevention."""

from __future__ import annotations

import re
import uuid
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.domain.enums import ApplicationStatus
from app.infrastructure.database.models import CandidateApplicationModel

logger = get_logger(__name__)


# Common role normalization patterns
_SENIORITY_PREFIXES = [
    "senior", "sr.", "sr", "junior", "jr.", "jr", "lead", "principal",
    "staff", "mid-level", "mid level", "entry-level", "entry level",
]

_ROLE_ABBREVIATIONS = [
    # Order matters: longer patterns first
    ("sr.", "senior"),
    ("jr.", "junior"),
    ("eng.", "engineer"),
    ("eng", "engineer"),
    ("dev", "developer"),
    ("mgr", "manager"),
]


def normalize_role(role: str) -> str:
    """Normalize a role title for comparison.

    Handles variations like:
    - "Senior QA Automation Engineer" vs "Sr. QA Automation Engineer"
    - Extra whitespace, casing differences
    """
    if not role:
        return ""

    normalized = role.strip().lower()

    # Replace common abbreviations
    for abbr, full in _ROLE_ABBREVIATIONS:
        # Case-insensitive whole-word or abbreviation replacement
        # For abbreviations with dots, match the exact string
        if "." in abbr:
            normalized = normalized.replace(abbr, full)
        else:
            # Word boundary match for non-dotted abbreviations
            normalized = re.sub(rf"\b{re.escape(abbr)}\b", full, normalized)

    # Remove extra whitespace
    normalized = re.sub(r"\s+", " ", normalized).strip()

    return normalized


def extract_seniority(role: str) -> Optional[str]:
    """Extract seniority level from a role title."""
    role_lower = role.lower().strip()
    for prefix in _SENIORITY_PREFIXES:
        if role_lower.startswith(prefix):
            return prefix.rstrip(".")
    return None


class ApplicationService:
    """Manages candidate applications and enforces duplicate prevention."""

    def __init__(self, session: AsyncSession):
        self._session = session

    async def check_duplicate_application(
        self,
        candidate_email: str,
        canonical_role: str,
        seniority: Optional[str] = None,
        job_id: Optional[str] = None,
        company_id: Optional[str] = None,
    ) -> Optional[CandidateApplicationModel]:
        """Check if a candidate already has an application for this role.

        Returns the existing application if found, None otherwise.
        Uses job_id as primary key when available, falls back to
        normalized role + seniority + company.
        """
        normalized = normalize_role(canonical_role)

        conditions = []

        # Primary check: same candidate + same job_id
        if job_id:
            conditions.append(
                and_(
                    CandidateApplicationModel.candidate_email == candidate_email.lower(),
                    CandidateApplicationModel.job_id == job_id,
                    CandidateApplicationModel.status.notin_([
                        ApplicationStatus.WITHDRAWN.value,
                        ApplicationStatus.REJECTED.value,
                    ]),
                )
            )

        # Fallback check: same candidate + same normalized role + seniority + company
        fallback_condition = and_(
            CandidateApplicationModel.candidate_email == candidate_email.lower(),
            CandidateApplicationModel.canonical_role == normalized,
            CandidateApplicationModel.status.notin_([
                ApplicationStatus.WITHDRAWN.value,
                ApplicationStatus.REJECTED.value,
            ]),
        )
        if seniority:
            fallback_condition = and_(
                fallback_condition,
                CandidateApplicationModel.seniority == seniority.lower(),
            )
        if company_id:
            fallback_condition = and_(
                fallback_condition,
                CandidateApplicationModel.company_id == company_id,
            )
        conditions.append(fallback_condition)

        stmt = select(CandidateApplicationModel).where(or_(*conditions)).limit(1)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_application(
        self,
        candidate_email: str,
        canonical_role: str,
        candidate_id: Optional[UUID] = None,
        interview_id: Optional[UUID] = None,
        job_id: Optional[str] = None,
        company_id: Optional[str] = None,
        seniority: Optional[str] = None,
        cv_filename: Optional[str] = None,
    ) -> CandidateApplicationModel:
        """Create a new application after checking for duplicates.

        Raises ValueError if duplicate application exists.
        """
        normalized = normalize_role(canonical_role)
        seniority_normalized = seniority.lower() if seniority else extract_seniority(canonical_role)

        # Check for duplicate
        existing = await self.check_duplicate_application(
            candidate_email=candidate_email,
            canonical_role=normalized,
            seniority=seniority_normalized,
            job_id=job_id,
            company_id=company_id,
        )

        if existing:
            logger.warning(
                "duplicate_application_blocked",
                candidate_email=candidate_email,
                canonical_role=normalized,
                existing_id=str(existing.id),
            )
            raise DuplicateApplicationError(
                f"This candidate already has an application for this role.",
                existing_application_id=existing.id,
            )

        application = CandidateApplicationModel(
            id=uuid.uuid4(),
            candidate_id=candidate_id,
            candidate_email=candidate_email.lower(),
            interview_id=interview_id,
            job_id=job_id,
            company_id=company_id,
            canonical_role=normalized,
            seniority=seniority_normalized,
            status=ApplicationStatus.APPLIED.value,
            cv_filename=cv_filename,
        )
        self._session.add(application)
        await self._session.flush()

        logger.info(
            "application_created",
            application_id=str(application.id),
            candidate_email=candidate_email,
            canonical_role=normalized,
        )
        return application

    async def get_application(self, application_id: UUID) -> Optional[CandidateApplicationModel]:
        """Get an application by ID."""
        stmt = select(CandidateApplicationModel).where(
            CandidateApplicationModel.id == application_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_applications(
        self,
        candidate_email: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[CandidateApplicationModel]:
        """List applications, optionally filtered by candidate email."""
        stmt = select(CandidateApplicationModel).order_by(
            CandidateApplicationModel.created_at.desc()
        )
        if candidate_email:
            stmt = stmt.where(
                CandidateApplicationModel.candidate_email == candidate_email.lower()
            )
        stmt = stmt.limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update_status(
        self, application_id: UUID, status: ApplicationStatus
    ) -> CandidateApplicationModel:
        """Update the status of an application."""
        stmt = select(CandidateApplicationModel).where(
            CandidateApplicationModel.id == application_id
        )
        result = await self._session.execute(stmt)
        application = result.scalar_one_or_none()
        if application is None:
            raise ValueError(f"Application {application_id} not found")

        application.status = status.value
        await self._session.flush()
        return application


class DuplicateApplicationError(Exception):
    """Raised when a candidate tries to apply to the same role twice."""

    def __init__(self, message: str, existing_application_id: Optional[UUID] = None):
        super().__init__(message)
        self.existing_application_id = existing_application_id
