"""Pydantic schemas for the Evaluation Agent."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DimensionEvaluation(BaseModel):
    """Evaluation of a single dimension for one answer."""

    dimension: str = Field(description="Evaluation dimension name")
    score: float = Field(description="Score 0-100")
    reasoning: str = Field(default="", description="Reasoning for the score")
    evidence: list[str] = Field(default_factory=list, description="Evidence from the answer")
    confidence: float = Field(default=0.7, description="Confidence 0-1")


class AnswerEvaluationResult(BaseModel):
    """Complete evaluation of a single answer across all dimensions."""

    evaluations: list[DimensionEvaluation] = Field(
        default_factory=list, description="Dimension-level evaluations"
    )
    next_action: str = Field(
        default="move_to_next_topic", description="Recommended next action"
    )
    follow_up_suggestion: str | None = Field(
        default=None, description="Suggested follow-up question"
    )
