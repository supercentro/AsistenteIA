"""Explanation preferences of a student in a subject. See docs/data-model.md.

Change `student-learning-profile`. A row holds two optional choices from closed sets, made by the
student and nothing else: no free text, no inference. The database refuses any other value, so a
stored value can only select one of the constant sentences of the prompt builder.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AnswerLength(enum.StrEnum):
    BRIEF = "brief"
    DETAILED = "detailed"


class ExplanationStyle(enum.StrEnum):
    STEP_BY_STEP = "step_by_step"
    WITH_EXAMPLES = "with_examples"


class StudentSubjectPreference(Base):
    """At most one row per student and subject; a row carries at least one choice."""

    __tablename__ = "student_subject_preferences"
    __table_args__ = (
        UniqueConstraint("student_id", "subject_id"),
        CheckConstraint("answer_length IN ('brief', 'detailed')", name="answer_length_known"),
        CheckConstraint(
            "explanation_style IN ('step_by_step', 'with_examples')", name="explanation_style_known"
        ),
        CheckConstraint(
            "answer_length IS NOT NULL OR explanation_style IS NOT NULL", name="not_all_null"
        ),
        # The cascade of a deleted subject finds its rows by this index (the unique key leads with
        # the student).
        Index(None, "subject_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    answer_length: Mapped[str | None] = mapped_column(String(16), nullable=True)
    explanation_style: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
