"""Pydantic schemas for the adaptive interview agent."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.enums import InterviewAction


class AnswerEvaluationOutput(BaseModel):
    """Quick evaluation of a candidate answer during the interview."""

    score: float = Field(description="Score 0-100 for this answer")
    confidence: float = Field(default=0.7, description="Confidence 0-1")
    key_points: list[str] = Field(default_factory=list, description="Key points noted")
    gaps_identified: list[str] = Field(default_factory=list, description="Gaps in the answer")
    next_action: str = Field(
        default="move_to_next_topic",
        description="Recommended next action: ask_follow_up, move_to_next_topic, increase_difficulty, decrease_difficulty, clarify, end_interview",
    )
    follow_up_question: str | None = Field(
        default=None, description="Follow-up question if next_action is ask_follow_up"
    )
    reasoning: str = Field(default="", description="Brief reasoning for the decision")


class InterviewDecision(BaseModel):
    """The adaptive agent's decision about what to do next."""

    action: str = Field(description="The decided action")
    next_question_index: int | None = Field(default=None, description="Index of next planned question")
    custom_question: str | None = Field(default=None, description="Custom follow-up question")
    difficulty_adjustment: str | None = Field(default=None, description="New difficulty level")
    reasoning: str = Field(default="", description="Why this decision was made")
