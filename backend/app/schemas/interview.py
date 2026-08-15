from __future__ import annotations
"""Pydantic schemas for interview API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.domain.enums import (
    HiringRecommendation,
    InterviewStatus,
    QuestionCategory,
    QuestionDifficulty,
    SkillMatchLevel,
)


# ---- Request Schemas ----


class CreateInterviewRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    num_questions: int = Field(default=10, ge=3, le=20)


class SubmitAnswerRequest(BaseModel):
    question_id: str
    answer_text: str
    duration_seconds: float = 0.0


class JobDescriptionUrlRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)


class AssignCandidateRequest(BaseModel):
    candidate_email: str = Field(..., min_length=1, max_length=255)
    candidate_name: str = Field(..., min_length=1, max_length=255)


# ---- Response Schemas ----


class InterviewResponse(BaseModel):
    id: UUID
    title: str | None = None
    status: InterviewStatus
    candidate_name: str | None = None
    job_title: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class InterviewDetailResponse(BaseModel):
    id: UUID
    title: str | None = None
    status: InterviewStatus
    candidate_name: str | None = None
    candidate_profile: dict | None = None
    job_title: str | None = None
    job_profile: dict | None = None
    skill_gap_data: dict | None = None
    interview_plan: dict | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SkillMatchResponse(BaseModel):
    skill: str
    level: SkillMatchLevel
    evidence: str = ""


class SkillGapResponse(BaseModel):
    overall_match_score: float
    skill_matches: list[SkillMatchResponse] = []
    skill_gaps: list[SkillMatchResponse] = []
    priority_validation_areas: list[str] = []


class InterviewQuestionResponse(BaseModel):
    question_id: str
    category: QuestionCategory
    skill: str
    difficulty: QuestionDifficulty
    question: str
    intent: str = ""


class InterviewPlanResponse(BaseModel):
    questions: list[InterviewQuestionResponse]
    total_questions: int
    estimated_duration_minutes: int


class NextQuestionResponse(BaseModel):
    question: InterviewQuestionResponse | None = None
    is_complete: bool = False
    progress: float = 0.0
    current_index: int = 0
    total_questions: int = 0


class SkillEvaluationResponse(BaseModel):
    skill: str
    score: float
    confidence: float
    evidence: list[str] = []
    demonstrated: bool = False


class InterviewReportResponse(BaseModel):
    interview_id: UUID
    candidate_name: str
    position: str
    overall_match_score: float
    technical_score: float
    problem_solving_score: float
    communication_score: float
    skill_evaluations: list[SkillEvaluationResponse] = []
    strengths: list[str] = []
    knowledge_gaps: list[str] = []
    validated_experience: list[str] = []
    areas_requiring_validation: list[str] = []
    interview_summary: str = ""
    recommendation: HiringRecommendation
    disclaimer: str = (
        "AI-generated assessment for decision support. "
        "Final hiring decisions should be made by qualified human reviewers."
    )

    class Config:
        from_attributes = True


class ErrorResponse(BaseModel):
    error: dict = Field(
        ..., description="Error details with code and message"
    )


class HealthResponse(BaseModel):
    status: str = "ok"
    environment: str
    services: dict[str, str] = {}
