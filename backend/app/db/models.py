import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    cv_uploads: Mapped[list["CVUpload"]] = relationship(back_populates="user")


class CVUpload(Base):
    __tablename__ = "cv_uploads"
    __table_args__ = (
        Index("idx_cv_uploads_user_id", "user_id"),
        Index("idx_cv_uploads_created_at", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )
    file_name: Mapped[str] = mapped_column(String, nullable=False)
    file_url: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False)
    progress_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    cv_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    feature_vector: Mapped[list[float] | None] = mapped_column(
        ARRAY(Float),
        nullable=True,
    )
    llm_model: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="gemini-2.0-flash",
        server_default=text("'gemini-2.0-flash'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    user: Mapped[User | None] = relationship(back_populates="cv_uploads")
    feedback_results: Mapped[list["FeedbackResult"]] = relationship(
        back_populates="cv_upload",
        cascade="all, delete-orphan",
    )
    rewrites: Mapped[list["Rewrite"]] = relationship(
        back_populates="cv_upload",
        cascade="all, delete-orphan",
    )


class FeedbackResult(Base):
    __tablename__ = "feedback_results"
    __table_args__ = (Index("idx_feedback_cv_id", "cv_upload_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    cv_upload_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cv_uploads.id", ondelete="CASCADE"),
        nullable=False,
    )
    scores: Mapped[dict] = mapped_column(JSONB, nullable=False)
    ml_result: Mapped[dict] = mapped_column(JSONB, nullable=False)
    feedback: Mapped[dict] = mapped_column(JSONB, nullable=False)
    jd_match: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    cv_upload: Mapped[CVUpload] = relationship(back_populates="feedback_results")


class ClusterProfile(Base):
    __tablename__ = "cluster_profiles"

    cluster_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cluster_name: Mapped[str] = mapped_column(String, nullable=False)
    cluster_description: Mapped[str] = mapped_column(Text, nullable=False)
    top_skills: Mapped[dict] = mapped_column(JSONB, nullable=False)


class Rewrite(Base):
    __tablename__ = "rewrites"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    cv_upload_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cv_uploads.id", ondelete="CASCADE"),
        nullable=False,
    )
    section: Mapped[str] = mapped_column(String, nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    rewritten_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    cv_upload: Mapped[CVUpload] = relationship(back_populates="rewrites")
