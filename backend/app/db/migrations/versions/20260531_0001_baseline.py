"""baseline

Revision ID: 20260531_0001
Revises:
Create Date: 2026-05-31 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20260531_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("hashed_password", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_table(
        "cv_uploads",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("file_name", sa.String(), nullable=False),
        sa.Column("file_url", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("progress_json", postgresql.JSONB(), nullable=True),
        sa.Column("cv_json", postgresql.JSONB(), nullable=True),
        sa.Column("feature_vector", postgresql.ARRAY(sa.Float()), nullable=True),
        sa.Column(
            "llm_model",
            sa.String(),
            server_default=sa.text("'gemini-2.0-flash'"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_table(
        "feedback_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "cv_upload_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cv_uploads.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("scores", postgresql.JSONB(), nullable=False),
        sa.Column("ml_result", postgresql.JSONB(), nullable=False),
        sa.Column("feedback", postgresql.JSONB(), nullable=False),
        sa.Column("jd_match", postgresql.JSONB(), nullable=True),
        sa.Column("token_count", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_table(
        "cluster_profiles",
        sa.Column("cluster_id", sa.Integer(), primary_key=True),
        sa.Column("cluster_name", sa.String(), nullable=False),
        sa.Column("cluster_description", sa.Text(), nullable=False),
        sa.Column("top_skills", postgresql.JSONB(), nullable=False),
    )
    op.create_table(
        "rewrites",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "cv_upload_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cv_uploads.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("section", sa.String(), nullable=False),
        sa.Column("original_text", sa.Text(), nullable=False),
        sa.Column("rewritten_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("idx_cv_uploads_user_id", "cv_uploads", ["user_id"])
    op.create_index(
        "idx_cv_uploads_created_at",
        "cv_uploads",
        [sa.text("created_at DESC")],
    )
    op.create_index("idx_feedback_cv_id", "feedback_results", ["cv_upload_id"])


def downgrade() -> None:
    op.drop_index("idx_feedback_cv_id", table_name="feedback_results")
    op.drop_index("idx_cv_uploads_created_at", table_name="cv_uploads")
    op.drop_index("idx_cv_uploads_user_id", table_name="cv_uploads")
    op.drop_table("rewrites")
    op.drop_table("cluster_profiles")
    op.drop_table("feedback_results")
    op.drop_table("cv_uploads")
    op.drop_table("users")
