"""Pydantic schemas for interview planning agent outputs."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.enums import QuestionCategory, QuestionDifficulty


class InterviewQuestionOutput(BaseModel):
    """A single interview question in the plan."""

    question_id: str = Field(description="Unique identifier (q1, q2, etc.)")
    category: str = Field(description="Question category")
    skill: str = Field(description="Skill being assessed")
    difficulty: str = Field(description="Difficulty level: easy, medium, hard, expert")
    question: str = Field(description="The actual interview question")
    intent: str = Field(default="", description="What you're trying to learn")
    expected_evidence: list[str] = Field(
        default_factory=list, description="What a strong answer would include"
    )
    follow_up_strategy: str = Field(
        default="", description="How to adapt based on answer quality"
    )


class InterviewPlanOutput(BaseModel):
    """Structured output from interview plan generation."""

    questions: list[InterviewQuestionOutput] = Field(
        description="Ordered list of interview questions"
    )
    total_questions: int = Field(description="Total number of questions")
    estimated_duration_minutes: int = Field(
        default=45, description="Estimated interview duration"
    )
