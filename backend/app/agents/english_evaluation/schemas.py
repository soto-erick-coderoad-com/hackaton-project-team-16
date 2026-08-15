"""Pydantic schemas for the English Communication Evaluation Agent."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DimensionScore(BaseModel):
    """Score for a single English communication dimension."""

    score: float = Field(description="Score 0-100")
    evidence: list[str] = Field(default_factory=list, description="Specific examples from transcript")
    reasoning: str = Field(default="", description="Explanation for the score")


class EnglishEvaluationResult(BaseModel):
    """Complete English communication evaluation result."""

    overall_score: float = Field(description="Weighted overall score 0-100")
    clarity: DimensionScore = Field(description="Clarity of communication")
    technical_vocabulary: DimensionScore = Field(description="Appropriate use of technical terms")
    comprehension: DimensionScore = Field(description="Understanding of questions")
    fluency: DimensionScore = Field(description="Natural flow of communication")
    grammar: DimensionScore = Field(description="Grammar (only when affecting understanding)")
    summary: str = Field(default="", description="2-3 sentence overall assessment")
    strengths: list[str] = Field(default_factory=list, description="Communication strengths")
    areas_for_improvement: list[str] = Field(default_factory=list, description="Areas for improvement")
