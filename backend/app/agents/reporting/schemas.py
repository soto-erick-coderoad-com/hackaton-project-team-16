"""Pydantic schemas for the Reporting Agent."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.enums import HiringRecommendation


class SkillEvaluationOutput(BaseModel):
    """Evaluation of a single skill in the report."""

    skill: str = Field(description="Skill name")
    score: float = Field(description="Score 0-100")
    confidence: float = Field(default=0.5, description="Confidence 0-1")
    evidence: list[str] = Field(default_factory=list, description="Evidence from interview")
    demonstrated: bool = Field(default=False, description="Whether skill was demonstrated")


class InterviewReportOutput(BaseModel):
    """Structured output from report generation."""

    candidate_name: str = Field(description="Candidate name")
    position: str = Field(description="Job position")
    overall_match_score: float = Field(description="Overall match 0-100")
    technical_score: float = Field(description="Technical score 0-100")
    problem_solving_score: float = Field(description="Problem solving score 0-100")
    communication_score: float = Field(description="Communication score 0-100")
    skill_evaluations: list[SkillEvaluationOutput] = Field(
        default_factory=list, description="Per-skill evaluations"
    )
    strengths: list[str] = Field(default_factory=list, description="Identified strengths")
    knowledge_gaps: list[str] = Field(default_factory=list, description="Knowledge gaps")
    validated_experience: list[str] = Field(
        default_factory=list, description="Experience validated during interview"
    )
    areas_requiring_validation: list[str] = Field(
        default_factory=list, description="Areas needing further assessment"
    )
    interview_summary: str = Field(default="", description="Narrative summary")
    recommendation: str = Field(
        default="further_validation",
        description="Recommendation: strong_match, match, further_validation, not_recommended",
    )
