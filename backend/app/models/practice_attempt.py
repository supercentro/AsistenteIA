"""Saved practice of a student. See docs/data-model.md (`practice_attempts`).

Change `practice-assessment`. A stored attempt never changes: it is graded once and no role can
update it. `question_id` is a historical value without a foreign key, so editing or deleting a
question rewrites nothing. No question text is stored.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

MAX_ANSWERS = 100
MAX_ATTEMPTS_PER_DOCUMENT = 50


class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"
    __table_args__ = (
        # Composite key: an attempt cannot carry a subject different from its document's.
        ForeignKeyConstraint(
            ["document_id", "subject_id"],
            ["documents.id", "documents.subject_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("student_id", "attempt_key"),
        Index(None, "student_id", "subject_id", "created_at"),
        Index(None, "document_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Chosen by the browser: a repeated submission stores nothing again.
    attempt_key: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.clock_timestamp()
    )


class PracticeAttemptAnswer(Base):
    __tablename__ = "practice_attempt_answers"
    __table_args__ = (
        CheckConstraint(f"position >= 0 AND position < {MAX_ANSWERS}", name="position_range"),
        CheckConstraint("question_revision >= 1", name="revision_positive"),
        CheckConstraint("selected_option >= 0 AND selected_option < 4", name="option_range"),
        CheckConstraint(
            "num_nulls(topic_title, topic_start_page, topic_end_page) IN (0, 3) "
            "AND topic_end_page >= topic_start_page",
            name="topic_snapshot",
        ),
        UniqueConstraint("attempt_id", "question_id"),
    )

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("practice_attempts.id", ondelete="CASCADE"),
        primary_key=True,
    )
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    question_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    question_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    selected_option: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    topic_title: Mapped[str | None] = mapped_column(String(200))
    topic_start_page: Mapped[int | None] = mapped_column(Integer)
    topic_end_page: Mapped[int | None] = mapped_column(Integer)
