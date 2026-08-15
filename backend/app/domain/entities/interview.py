"""Interview domain entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID

from app.domain.enums import (
    EvaluationDimension,
    HiringRecommendation,
    InterviewAction,
    InterviewStatus,
    QuestionCategory,
    QuestionDifficulty,
    SkillMatchLevel,
)


@dataclass
class CandidateProfile:
    name: str
    email: str = ""
    years_of_experience: int = 0
    current_role: str = ""
    roles: list[str] = field(default_factory=list)
    technical_skills: list[str] = field(default_factory=list)
    programming_languages: list[str] = field(default_factory=list)
    frameworks: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    relevant_experience: list[str] = field(default_factory=list)


@dataclass
class JobRequirementProfile:
    title: str
    seniority: str = ""
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    required_experience_years: int = 0
    responsibilities: list[str] = field(default_factory=list)
    technical_competencies: list[str] = field(default_factory=list)


@dataclass
class SkillMatch:
    skill: str
    level: SkillMatchLevel
    evidence: str = ""


@dataclass
class SkillGapAnalysis:
    overall_match_score: float
    skill_matches: list[SkillMatch] = field(default_factory=list)
    skill_gaps: list[SkillMatch] = field(default_factory=list)
    priority_validation_areas: list[str] = field(default_factory=list)


@dataclass
class InterviewQuestion:
    question_id: str
    category: QuestionCategory
    skill: str
    difficulty: QuestionDifficulty
    question: str
    intent: str
    expected_evidence: list[str] = field(default_factory=list)
    follow_up_strategy: str = ""


@dataclass
class InterviewAnswer:
    question_id: str
    answer_text: str
    duration_seconds: float = 0.0
    timestamp: Optional[datetime] = None


@dataclass
class EvaluationScore:
    dimension: EvaluationDimension
    score: float
    reasoning: str = ""
    evidence: list[str] = field(default_factory=list)
    confidence: float = 0.0


@dataclass
class SkillEvaluation:
    skill: str
    score: float
    confidence: float
    evidence: list[str] = field(default_factory=list)
    demonstrated: bool = False


@dataclass
class InterviewReport:
    interview_id: UUID
    candidate_name: str
    position: str
    overall_match_score: float
    technical_score: float
    problem_solving_score: float
    communication_score: float
    skill_evaluations: list[SkillEvaluation] = field(default_factory=list)
    strengths: list[str] = field(default_factory=list)
    knowledge_gaps: list[str] = field(default_factory=list)
    validated_experience: list[str] = field(default_factory=list)
    areas_requiring_validation: list[str] = field(default_factory=list)
    interview_summary: str = ""
    recommendation: HiringRecommendation = HiringRecommendation.FURTHER_VALIDATION
    disclaimer: str = (
        "AI-generated assessment for decision support. "
        "Final hiring decisions should be made by qualified human reviewers."
    )


@dataclass
class InterviewState:
    interview_id: UUID
    status: InterviewStatus
    current_question_index: int = 0
    questions: list[InterviewQuestion] = field(default_factory=list)
    answers: list[InterviewAnswer] = field(default_factory=list)
    evaluated_skills: list[str] = field(default_factory=list)
    remaining_skills: list[str] = field(default_factory=list)
    current_difficulty: QuestionDifficulty = QuestionDifficulty.MEDIUM
    next_action: InterviewAction = InterviewAction.MOVE_TO_NEXT_TOPIC
    conversation_context: list[dict] = field(default_factory=list)
