"""Pydantic schemas for skill gap analysis agent outputs."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.enums import SkillMatchLevel


class SkillMatchOutput(BaseModel):
    """A single skill match/gap classification."""

    skill: str = Field(description="The skill being evaluated")
    level: str = Field(description="Match level: strong_match, match, partial_match, missing, needs_validation")
    evidence: str = Field(default="", description="Brief evidence or reasoning for classification")


class SkillGapAnalysisOutput(BaseModel):
    """Structured output from skill gap analysis."""

    overall_match_score: float = Field(
        description="Overall match percentage between 0 and 100",
    )
    skill_matches: list[SkillMatchOutput] = Field(
        default_factory=list,
        description="Skills where candidate matches or exceeds requirements",
    )
    skill_gaps: list[SkillMatchOutput] = Field(
        default_factory=list,
        description="Skills where candidate has gaps or needs validation",
    )
    priority_validation_areas: list[str] = Field(
        default_factory=list,
        description="Skills that should be explored during the interview",
    )
