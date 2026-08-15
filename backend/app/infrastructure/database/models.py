"""SQLAlchemy database models."""



import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.session import Base


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="interviewed")
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    interviews: Mapped[list["InterviewModel"]] = relationship(
        back_populates="user", foreign_keys="InterviewModel.user_id"
    )
    recruited_interviews: Mapped[list["InterviewModel"]] = relationship(
        back_populates="recruiter", foreign_keys="InterviewModel.recruiter_id"
    )


class CandidateModel(Base):
    __tablename__ = "candidates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=True)
    resume_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    profile_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    skills: Mapped[list["CandidateSkillModel"]] = relationship(back_populates="candidate")
    interviews: Mapped[list["InterviewModel"]] = relationship(back_populates="candidate")


class CandidateSkillModel(Base):
    __tablename__ = "candidate_skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidates.id"), nullable=False
    )
    skill_name: Mapped[str] = mapped_column(String(255), nullable=False)
    proficiency_level: Mapped[str] = mapped_column(String(50), nullable=True)
    years_of_experience: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    candidate: Mapped["CandidateModel"] = relationship(back_populates="skills")


class JobDescriptionModel(Base):
    __tablename__ = "job_descriptions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    profile_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    requirements: Mapped[list["JobRequirementModel"]] = relationship(back_populates="job_description")
    interviews: Mapped[list["InterviewModel"]] = relationship(back_populates="job_description")


class JobRequirementModel(Base):
    __tablename__ = "job_requirements"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_description_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_descriptions.id"), nullable=False
    )
    skill_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_required: Mapped[bool] = mapped_column(default=True)
    category: Mapped[str] = mapped_column(String(100), nullable=True)

    job_description: Mapped["JobDescriptionModel"] = relationship(back_populates="requirements")


class InterviewModel(Base):
    __tablename__ = "interviews"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    recruiter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    candidate_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidates.id"), nullable=True
    )
    job_description_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_descriptions.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(50), default="draft", nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=True)
    skill_gap_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    interview_plan: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    interview_state: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[Optional["UserModel"]] = relationship(
        back_populates="interviews", foreign_keys=[user_id]
    )
    recruiter: Mapped[Optional["UserModel"]] = relationship(
        back_populates="recruited_interviews", foreign_keys=[recruiter_id]
    )
    candidate: Mapped[Optional["CandidateModel"]] = relationship(back_populates="interviews")
    job_description: Mapped[Optional["JobDescriptionModel"]] = relationship(back_populates="interviews")
    questions: Mapped[list["InterviewQuestionModel"]] = relationship(back_populates="interview")
    answers: Mapped[list["InterviewAnswerModel"]] = relationship(back_populates="interview")
    evaluations: Mapped[list["EvaluationModel"]] = relationship(back_populates="interview")
    report: Mapped[Optional["InterviewReportModel"]] = relationship(back_populates="interview", uselist=False)


class InterviewQuestionModel(Base):
    __tablename__ = "interview_questions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id"), nullable=False
    )
    question_id: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    skill: Mapped[str] = mapped_column(String(255), nullable=False)
    difficulty: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str] = mapped_column(Text, nullable=True)
    expected_evidence: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    follow_up_strategy: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    bank_question_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    interview: Mapped["InterviewModel"] = relationship(back_populates="questions")


class InterviewAnswerModel(Base):
    __tablename__ = "interview_answers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id"), nullable=False
    )
    question_id: Mapped[str] = mapped_column(String(100), nullable=False)
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    interview: Mapped["InterviewModel"] = relationship(back_populates="answers")


class EvaluationModel(Base):
    __tablename__ = "evaluations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id"), nullable=False
    )
    question_id: Mapped[str] = mapped_column(String(100), nullable=True)
    dimension: Mapped[str] = mapped_column(String(100), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reasoning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    interview: Mapped["InterviewModel"] = relationship(back_populates="evaluations")


class InterviewReportModel(Base):
    __tablename__ = "interview_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id"), unique=True, nullable=False
    )
    candidate_name: Mapped[str] = mapped_column(String(255), nullable=False)
    position: Mapped[str] = mapped_column(String(500), nullable=False)
    overall_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    technical_score: Mapped[float] = mapped_column(Float, nullable=False)
    problem_solving_score: Mapped[float] = mapped_column(Float, nullable=False)
    communication_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_evaluations: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    strengths: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    knowledge_gaps: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    validated_experience: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    areas_requiring_validation: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    interview_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    report_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    interview: Mapped["InterviewModel"] = relationship(back_populates="report")



# ===========================================================================
# Question Bank Models
# ===========================================================================


class QuestionBankModel(Base):
    """Reusable interview questions with rich metadata."""
    __tablename__ = "question_bank"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    profile: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    seniority: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    technology: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    skill: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, default="technical")
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")
    language: Mapped[str] = mapped_column(String(20), nullable=False, default="English")
    source: Mapped[str] = mapped_column(String(50), nullable=False, default="question_bank")
    mandatory: Mapped[bool] = mapped_column(default=False)
    active: Mapped[bool] = mapped_column(default=True)
    human_approved: Mapped[bool] = mapped_column(default=False)
    quality_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    average_rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    tags: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    metadata_extra: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    versions: Mapped[list["QuestionVersionModel"]] = relationship(back_populates="question")
    feedbacks: Mapped[list["QuestionFeedbackModel"]] = relationship(back_populates="question")


class QuestionVersionModel(Base):
    """Tracks question edits for historical integrity."""
    __tablename__ = "question_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("question_bank.id"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    change_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    question: Mapped["QuestionBankModel"] = relationship(back_populates="versions")


class QuestionFeedbackModel(Base):
    """Human feedback on questions for continuous improvement."""
    __tablename__ = "question_feedback"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("question_bank.id"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    interview_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id"), nullable=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    approved: Mapped[Optional[bool]] = mapped_column(nullable=True)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    question: Mapped["QuestionBankModel"] = relationship(back_populates="feedbacks")


# ===========================================================================
# Candidate Application Models
# ===========================================================================


class CandidateApplicationModel(Base):
    """Tracks candidate applications to prevent duplicates."""
    __tablename__ = "candidate_applications"
    __table_args__ = (
        UniqueConstraint("candidate_email", "job_id", name="uq_candidate_job"),
        UniqueConstraint(
            "candidate_email", "company_id", "canonical_role", "seniority",
            name="uq_candidate_role_fallback"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    candidate_email: Mapped[str] = mapped_column(String(255), nullable=False)
    interview_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id"), nullable=True
    )
    job_id: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    company_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    canonical_role: Mapped[str] = mapped_column(String(500), nullable=False)
    seniority: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="applied")
    cv_filename: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


# ===========================================================================
# Interview Policy / Configuration Models
# ===========================================================================


class InterviewPolicyModel(Base):
    """Configurable interview policy per profile/seniority."""
    __tablename__ = "interview_policies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile: Mapped[str] = mapped_column(String(255), nullable=False)
    seniority: Mapped[str] = mapped_column(String(100), nullable=False)
    categories_config: Mapped[dict] = mapped_column(JSON, nullable=False)
    # e.g. {"technical": {"required": true, "minimum_questions": 5}, ...}
    total_questions: Mapped[int] = mapped_column(Integer, default=12)
    jd_question_percentage: Mapped[int] = mapped_column(Integer, default=60)
    cv_question_percentage: Mapped[int] = mapped_column(Integer, default=40)
    active: Mapped[bool] = mapped_column(default=True)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class InterviewConfigurationModel(Base):
    """Per-interview configuration set by recruiter."""
    __tablename__ = "interview_configurations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interviews.id"), unique=True, nullable=False
    )
    total_questions: Mapped[int] = mapped_column(Integer, default=12)
    jd_question_percentage: Mapped[int] = mapped_column(Integer, default=60)
    cv_question_percentage: Mapped[int] = mapped_column(Integer, default=40)
    show_question_text: Mapped[bool] = mapped_column(default=True)
    voice_gender: Mapped[str] = mapped_column(String(20), default="female")
    allow_candidate_voice_selection: Mapped[bool] = mapped_column(default=False)
    categories_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    # e.g. {"technical": true, "behavioral": true, "leadership": false, ...}
    use_mandatory_questions: Mapped[bool] = mapped_column(default=True)
    reuse_approved_questions: Mapped[bool] = mapped_column(default=True)
    generate_only_when_needed: Mapped[bool] = mapped_column(default=True)
    minimum_match_percentage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


# ===========================================================================
# Taxonomy Models
# ===========================================================================


class TaxonomySkillModel(Base):
    """Canonical skill taxonomy with synonyms."""
    __tablename__ = "taxonomy_skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    synonyms: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    # e.g. ["UI Automation", "Web Automation", "Browser Automation Testing"]
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TaxonomyTechnologyModel(Base):
    """Canonical technology taxonomy with synonyms."""
    __tablename__ = "taxonomy_technologies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    synonyms: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    # e.g. ["Playwright JS", "Microsoft Playwright"]
    related_skills: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TaxonomyRoleModel(Base):
    """Canonical role taxonomy for normalization."""
    __tablename__ = "taxonomy_roles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    synonyms: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    job_family: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    seniority_levels: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TaxonomyAcronymModel(Base):
    """Acronym expansion knowledge base."""
    __tablename__ = "taxonomy_acronyms"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    acronym: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    expansion: Mapped[str] = mapped_column(String(500), nullable=False)
    synonyms: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    related_technologies: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    related_skills: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
