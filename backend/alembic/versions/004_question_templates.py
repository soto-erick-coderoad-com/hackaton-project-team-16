"""Add question_templates table for mandatory reusable questions.

Revision ID: 004
Revises: 003
Create Date: 2026-08-17
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "question_templates",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("category", sa.String(50), nullable=False, server_default="soft_skills"),
        sa.Column("scope", sa.String(20), nullable=False, server_default="global"),
        sa.Column("position_title", sa.String(255), nullable=True),
        sa.Column("difficulty", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("intent", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_question_templates_scope", "question_templates", ["scope"])
    op.create_index("ix_question_templates_position", "question_templates", ["position_title"])
    op.create_index("ix_question_templates_active", "question_templates", ["active"])
    op.create_index("ix_question_templates_category", "question_templates", ["category"])


def downgrade() -> None:
    op.drop_table("question_templates")
