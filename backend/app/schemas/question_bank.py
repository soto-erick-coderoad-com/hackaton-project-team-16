"""Pydantic schemas for question bank management."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class QuestionBankCreate(BaseModel):
    """Request schema for creating a question bank entry."""
    question_text: str = Field(..., min_length=10, max_length=2000)
    profile: Optional[str] = None
    role: Optional[str] = None
    seniority: Optional[str] = None
    technology: Optional[str] = None
    skill: Optional[str] = None
    category: str = "technical"
    difficulty: str = "medium"
    language: str = "English"
    mandatory: bool = False
    tags: Optional[list[str]] = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        valid = {
            "technical", "behavioral", "leadership", "cultural_fit",
            "problem_solving", "experience_validation", "communication",
            "technical_fundamentals", "architecture_design",
        }
        if v.lower() not in valid:
            raise ValueError(f"Invalid category. Must be one of: {', '.join(sorted(valid))}")
        return v.lower()

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v: str) -> str:
        valid = {"easy", "medium", "hard", "expert"}
        if v.lower() not in valid:
            raise ValueError(f"Invalid difficulty. Must be one of: {', '.join(sorted(valid))}")
        return v.lower()


class QuestionBankUpdate(BaseModel):
    """Request schema for updating a question bank entry."""
    question_text: Optional[str] = Field(None, min_length=10, max_length=2000)
    profile: Optional[str] = None
    role: Optional[str] = None
    seniority: Optional[str] = None
    technology: Optional[str] = None
    skill: Optional[str] = None
    category: Optional[str] = None
    difficulty: Optional[str] = None
    language: Optional[str] = None
    mandatory: Optional[bool] = None
    active: Optional[bool] = None
    tags: Optional[list[str]] = None


class QuestionBankResponse(BaseModel):
    """Response schema for a question bank entry."""
    id: UUID
    question_text: str
    profile: Optional[str] = None
    role: Optional[str] = None
    seniority: Optional[str] = None
    technology: Optional[str] = None
    skill: Optional[str] = None
    category: str
    difficulty: str
    language: str
    source: str
    mandatory: bool
    active: bool
    human_approved: bool
    quality_score: Optional[float] = None
    usage_count: int = 0
    average_rating: Optional[float] = None
    tags: Optional[list[str]] = None
    version: int = 1
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class QuestionBankListResponse(BaseModel):
    """Paginated response for question bank listing."""
    questions: list[QuestionBankResponse]
    total: int
    page: int = 1
    page_size: int = 20


class QuestionFeedbackCreate(BaseModel):
    """Request schema for submitting feedback on a question."""
    rating: int = Field(..., ge=1, le=5)
    approved: Optional[bool] = None
    comment: Optional[str] = Field(None, max_length=1000)
    interview_id: Optional[UUID] = None


class QuestionFeedbackResponse(BaseModel):
    """Response schema for question feedback."""
    id: UUID
    question_id: UUID
    user_id: UUID
    interview_id: Optional[UUID] = None
    rating: int
    approved: Optional[bool] = None
    comment: Optional[str] = None
    created_at: Optional[datetime] = None


class QuestionBankFilter(BaseModel):
    """Filter parameters for question bank search."""
    profile: Optional[str] = None
    role: Optional[str] = None
    seniority: Optional[str] = None
    technology: Optional[str] = None
    skill: Optional[str] = None
    category: Optional[str] = None
    difficulty: Optional[str] = None
    language: Optional[str] = None
    source: Optional[str] = None
    mandatory: Optional[bool] = None
    active: Optional[bool] = None
    human_approved: Optional[bool] = None
    min_rating: Optional[float] = None
    search_text: Optional[str] = None
    page: int = 1
    page_size: int = 20


class QuestionCSVRow(BaseModel):
    """Schema for a single CSV upload row."""
    question: str
    profile: Optional[str] = None
    technology: Optional[str] = None
    seniority: Optional[str] = None
    category: str = "technical"
    difficulty: str = "medium"
    language: str = "English"
    mandatory: bool = False
