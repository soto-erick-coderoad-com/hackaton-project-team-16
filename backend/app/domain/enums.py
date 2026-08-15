"""Domain enumerations."""

from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    RECRUITER = "recruiter"
    INTERVIEWED = "interviewed"


class InterviewStatus(str, Enum):
    DRAFT = "draft"
    JOB_ANALYZED = "job_analyzed"
    CANDIDATE_ASSIGNED = "candidate_assigned"
    DOCUMENTS_UPLOADED = "documents_uploaded"
    ANALYZING = "analyzing"
    ANALYSIS_READY = "analysis_ready"
    PLANNING = "planning"
    READY = "ready"
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    COMPLETED = "completed"
    EVALUATING = "evaluating"
    REPORT_READY = "report_ready"
    FAILED = "failed"


class SkillMatchLevel(str, Enum):
    STRONG_MATCH = "strong_match"
    MATCH = "match"
    PARTIAL_MATCH = "partial_match"
    MISSING = "missing"
    NEEDS_VALIDATION = "needs_validation"


class InterviewAction(str, Enum):
    ASK_FOLLOW_UP = "ask_follow_up"
    MOVE_TO_NEXT_TOPIC = "move_to_next_topic"
    VALIDATE_SKILL = "validate_skill"
    INCREASE_DIFFICULTY = "increase_difficulty"
    DECREASE_DIFFICULTY = "decrease_difficulty"
    CLARIFY = "clarify"
    END_INTERVIEW = "end_interview"


class QuestionCategory(str, Enum):
    INTRODUCTION = "introduction"
    TECHNICAL = "technical"
    TECHNICAL_FUNDAMENTALS = "technical_fundamentals"
    EXPERIENCE_VALIDATION = "experience_validation"
    PROBLEM_SOLVING = "problem_solving"
    ARCHITECTURE_DESIGN = "architecture_design"
    SKILL_GAP_VALIDATION = "skill_gap_validation"
    BEHAVIORAL = "behavioral"
    LEADERSHIP = "leadership"
    CULTURAL_FIT = "cultural_fit"
    COMMUNICATION = "communication"
    CLOSING = "closing"


class QuestionDifficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"


class QuestionSource(str, Enum):
    """Where a question originated from."""
    MANDATORY = "mandatory"
    QUESTION_BANK = "question_bank"
    POSITIVE_FEEDBACK = "positive_feedback"
    JOB_DESCRIPTION = "job_description"
    CANDIDATE_CV = "candidate_cv"
    JOB_AND_CV = "job_and_cv"
    BEHAVIORAL = "behavioral"
    LEADERSHIP = "leadership"
    CULTURAL_FIT = "cultural_fit"
    GENERATED = "generated"


class ApplicationStatus(str, Enum):
    """Status of a candidate application."""
    APPLIED = "applied"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    WITHDRAWN = "withdrawn"
    REJECTED = "rejected"


class VoiceGender(str, Enum):
    """Voice gender preference for interviews."""
    MALE = "male"
    FEMALE = "female"


class HiringRecommendation(str, Enum):
    STRONG_MATCH = "strong_match"
    MATCH = "match"
    FURTHER_VALIDATION = "further_validation"
    NOT_RECOMMENDED = "not_recommended"


class EvaluationDimension(str, Enum):
    TECHNICAL_ACCURACY = "technical_accuracy"
    DEPTH_OF_KNOWLEDGE = "depth_of_knowledge"
    PROBLEM_SOLVING = "problem_solving"
    COMMUNICATION = "communication"
    RELEVANCE = "relevance"
    EXPERIENCE_VALIDATION = "experience_validation"
    JOB_ALIGNMENT = "job_alignment"
    ENGLISH_COMMUNICATION = "english_communication"
