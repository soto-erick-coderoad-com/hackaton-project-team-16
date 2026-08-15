"""Pydantic schemas for candidate application management."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class CandidateApplicationCreate(BaseModel):
    """Request schema for creating an application record."""
    candidate_email: str = Field(..., min_length=1)
    job_id: Optional[str] = None
    company_id: Optional[str] = None
    canonical_role: str = Field(..., min_length=1)
    seniority: Optional[str] = None


class CandidateApplicationResponse(BaseModel):
    """Response schema for a candidate application."""
    id: UUID
    candidate_id: Optional[UUID] = None
    candidate_email: str
    interview_id: Optional[UUID] = None
    job_id: Optional[str] = None
    company_id: Optional[str] = None
    canonical_role: str
    seniority: Optional[str] = None
    status: str
    cv_filename: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class DuplicateApplicationError(BaseModel):
    """Error response when duplicate application is detected."""
    error: str = "DUPLICATE_APPLICATION"
    message: str = "This candidate already has an application for this role. Duplicate applications are not allowed."
    existing_application_id: Optional[UUID] = None
