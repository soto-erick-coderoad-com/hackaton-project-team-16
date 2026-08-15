"""Pydantic schemas for interview configuration."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class InterviewConfigurationCreate(BaseModel):
    """Request schema for creating/updating interview configuration."""
    total_questions: int = Field(default=12, ge=3, le=30)
    jd_question_percentage: int = Field(default=60, ge=0, le=100)
    cv_question_percentage: int = Field(default=40, ge=0, le=100)
    show_question_text: bool = True
    voice_gender: str = "female"
    allow_candidate_voice_selection: bool = False
    categories_config: Optional[dict] = None
    use_mandatory_questions: bool = True
    reuse_approved_questions: bool = True
    generate_only_when_needed: bool = True
    minimum_match_percentage: Optional[int] = Field(default=None, ge=0, le=100)

    @field_validator("cv_question_percentage")
    @classmethod
    def validate_percentages(cls, v: int, info) -> int:
        jd_pct = info.data.get("jd_question_percentage", 60)
        if jd_pct + v != 100:
            raise ValueError("jd_question_percentage + cv_question_percentage must equal 100")
        return v

    @field_validator("voice_gender")
    @classmethod
    def validate_voice_gender(cls, v: str) -> str:
        if v.lower() not in {"male", "female"}:
            raise ValueError("voice_gender must be 'male' or 'female'")
        return v.lower()


class InterviewConfigurationResponse(BaseModel):
    """Response schema for interview configuration."""
    id: UUID
    interview_id: UUID
    total_questions: int
    jd_question_percentage: int
    cv_question_percentage: int
    show_question_text: bool
    voice_gender: str
    allow_candidate_voice_selection: bool
    categories_config: Optional[dict] = None
    use_mandatory_questions: bool
    reuse_approved_questions: bool
    generate_only_when_needed: bool
    minimum_match_percentage: Optional[int] = None


class InterviewPolicyCreate(BaseModel):
    """Request schema for creating an interview policy."""
    profile: str = Field(..., min_length=1)
    seniority: str = Field(..., min_length=1)
    categories_config: dict = Field(...)
    total_questions: int = Field(default=12, ge=3, le=30)
    jd_question_percentage: int = Field(default=60, ge=0, le=100)
    cv_question_percentage: int = Field(default=40, ge=0, le=100)

    @field_validator("cv_question_percentage")
    @classmethod
    def validate_percentages(cls, v: int, info) -> int:
        jd_pct = info.data.get("jd_question_percentage", 60)
        if jd_pct + v != 100:
            raise ValueError("jd_question_percentage + cv_question_percentage must equal 100")
        return v


class InterviewPolicyResponse(BaseModel):
    """Response schema for interview policy."""
    id: UUID
    profile: str
    seniority: str
    categories_config: dict
    total_questions: int
    jd_question_percentage: int
    cv_question_percentage: int
    active: bool
