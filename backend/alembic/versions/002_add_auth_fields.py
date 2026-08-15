"""Add authentication fields to users table

Revision ID: 002
Revises: 001
Create Date: 2024-01-02 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add role and password fields to users
    op.add_column("users", sa.Column("role", sa.String(20), nullable=False, server_default="interviewed"))
    op.add_column("users", sa.Column("hashed_password", sa.String(255), nullable=False, server_default=""))
    op.add_column("users", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")))

    # Add recruiter_id to interviews to track which recruiter created it
    op.add_column("interviews", sa.Column("recruiter_id", UUID(as_uuid=True), nullable=True))
    op.create_foreign_key(
        "fk_interviews_recruiter_id",
        "interviews",
        "users",
        ["recruiter_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_interviews_recruiter_id", "interviews", type_="foreignkey")
    op.drop_column("interviews", "recruiter_id")
    op.drop_column("users", "is_active")
    op.drop_column("users", "hashed_password")
    op.drop_column("users", "role")
