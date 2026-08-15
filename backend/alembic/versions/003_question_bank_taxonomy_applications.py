"""Add question bank, taxonomy, candidate applications, interview configuration tables.

Revision ID: 003
Revises: 002
Create Date: 2026-08-15
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers
revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- Question Bank ---
    op.create_table(
        "question_bank",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("profile", sa.String(255), nullable=True),
        sa.Column("role", sa.String(255), nullable=True),
        sa.Column("seniority", sa.String(100), nullable=True),
        sa.Column("technology", sa.String(255), nullable=True),
        sa.Column("skill", sa.String(255), nullable=True),
        sa.Column("category", sa.String(50), nullable=False, server_default="technical"),
        sa.Column("difficulty", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("language", sa.String(20), nullable=False, server_default="English"),
        sa.Column("source", sa.String(50), nullable=False, server_default="question_bank"),
        sa.Column("mandatory", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("human_approved", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("quality_score", sa.Float(), nullable=True),
        sa.Column("usage_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("average_rating", sa.Float(), nullable=True),
        sa.Column("tags", sa.JSON(), nullable=True),
        sa.Column("metadata_extra", sa.JSON(), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1")),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_question_bank_profile", "question_bank", ["profile"])
    op.create_index("ix_question_bank_technology", "question_bank", ["technology"])
    op.create_index("ix_question_bank_category", "question_bank", ["category"])
    op.create_index("ix_question_bank_seniority", "question_bank", ["seniority"])
    op.create_index("ix_question_bank_source", "question_bank", ["source"])
    op.create_index("ix_question_bank_mandatory", "question_bank", ["mandatory"])
    op.create_index("ix_question_bank_active", "question_bank", ["active"])

    # --- Question Versions ---
    op.create_table(
        "question_versions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("question_id", UUID(as_uuid=True), sa.ForeignKey("question_bank.id"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("change_summary", sa.Text(), nullable=True),
        sa.Column("updated_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_question_versions_question_id", "question_versions", ["question_id"])

    # --- Question Feedback ---
    op.create_table(
        "question_feedback",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("question_id", UUID(as_uuid=True), sa.ForeignKey("question_bank.id"), nullable=False),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("interview_id", UUID(as_uuid=True), sa.ForeignKey("interviews.id"), nullable=True),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("approved", sa.Boolean(), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_question_feedback_question_id", "question_feedback", ["question_id"])
    op.create_index("ix_question_feedback_user_id", "question_feedback", ["user_id"])

    # --- Candidate Applications ---
    op.create_table(
        "candidate_applications",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("candidate_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("candidate_email", sa.String(255), nullable=False),
        sa.Column("interview_id", UUID(as_uuid=True), sa.ForeignKey("interviews.id"), nullable=True),
        sa.Column("job_id", sa.String(500), nullable=True),
        sa.Column("company_id", sa.String(255), nullable=True),
        sa.Column("canonical_role", sa.String(500), nullable=False),
        sa.Column("seniority", sa.String(100), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="applied"),
        sa.Column("cv_filename", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("candidate_email", "job_id", name="uq_candidate_job"),
        sa.UniqueConstraint("candidate_email", "company_id", "canonical_role", "seniority", name="uq_candidate_role_fallback"),
    )
    op.create_index("ix_candidate_applications_email", "candidate_applications", ["candidate_email"])
    op.create_index("ix_candidate_applications_job_id", "candidate_applications", ["job_id"])
    op.create_index("ix_candidate_applications_canonical_role", "candidate_applications", ["canonical_role"])

    # --- Interview Policies ---
    op.create_table(
        "interview_policies",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("profile", sa.String(255), nullable=False),
        sa.Column("seniority", sa.String(100), nullable=False),
        sa.Column("categories_config", sa.JSON(), nullable=False),
        sa.Column("total_questions", sa.Integer(), server_default=sa.text("12")),
        sa.Column("jd_question_percentage", sa.Integer(), server_default=sa.text("60")),
        sa.Column("cv_question_percentage", sa.Integer(), server_default=sa.text("40")),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_interview_policies_profile", "interview_policies", ["profile"])
    op.create_index("ix_interview_policies_seniority", "interview_policies", ["seniority"])

    # --- Interview Configuration ---
    op.create_table(
        "interview_configurations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("interview_id", UUID(as_uuid=True), sa.ForeignKey("interviews.id"), unique=True, nullable=False),
        sa.Column("total_questions", sa.Integer(), server_default=sa.text("12")),
        sa.Column("jd_question_percentage", sa.Integer(), server_default=sa.text("60")),
        sa.Column("cv_question_percentage", sa.Integer(), server_default=sa.text("40")),
        sa.Column("show_question_text", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("voice_gender", sa.String(20), server_default="female"),
        sa.Column("allow_candidate_voice_selection", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("categories_config", sa.JSON(), nullable=True),
        sa.Column("use_mandatory_questions", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("reuse_approved_questions", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("generate_only_when_needed", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- Taxonomy Skills ---
    op.create_table(
        "taxonomy_skills",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("canonical_name", sa.String(255), unique=True, nullable=False),
        sa.Column("synonyms", sa.JSON(), nullable=True),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- Taxonomy Technologies ---
    op.create_table(
        "taxonomy_technologies",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("canonical_name", sa.String(255), unique=True, nullable=False),
        sa.Column("synonyms", sa.JSON(), nullable=True),
        sa.Column("related_skills", sa.JSON(), nullable=True),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- Taxonomy Roles ---
    op.create_table(
        "taxonomy_roles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("canonical_name", sa.String(255), unique=True, nullable=False),
        sa.Column("synonyms", sa.JSON(), nullable=True),
        sa.Column("job_family", sa.String(255), nullable=True),
        sa.Column("seniority_levels", sa.JSON(), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- Taxonomy Acronyms ---
    op.create_table(
        "taxonomy_acronyms",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("acronym", sa.String(50), unique=True, nullable=False),
        sa.Column("expansion", sa.String(500), nullable=False),
        sa.Column("synonyms", sa.JSON(), nullable=True),
        sa.Column("related_technologies", sa.JSON(), nullable=True),
        sa.Column("related_skills", sa.JSON(), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- Add source column to existing interview_questions table ---
    op.add_column(
        "interview_questions",
        sa.Column("source", sa.String(50), nullable=True),
    )
    op.add_column(
        "interview_questions",
        sa.Column("bank_question_id", UUID(as_uuid=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("interview_questions", "bank_question_id")
    op.drop_column("interview_questions", "source")
    op.drop_table("taxonomy_acronyms")
    op.drop_table("taxonomy_roles")
    op.drop_table("taxonomy_technologies")
    op.drop_table("taxonomy_skills")
    op.drop_table("interview_configurations")
    op.drop_table("interview_policies")
    op.drop_table("candidate_applications")
    op.drop_table("question_feedback")
    op.drop_table("question_versions")
    op.drop_table("question_bank")
