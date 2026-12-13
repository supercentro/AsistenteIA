"""Practice questions of a subject. See docs/data-model.md (`practice_questions`).

Change `practice-question-bank`. Text derived from the material, written by the model and reviewed
by the teacher. No column refers to a person.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    SmallInteger,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

QUESTION_MAX_LENGTH = 500
OPTION_MAX_LENGTH = 200
EXPLANATION_MAX_LENGTH = 1_000
OPTION_COUNT = 4


class QuestionState(enum.StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"


class PracticeQuestion(Base):
    __tablename__ = "practice_questions"
    __table_args__ = (
        # Composite key: a question cannot carry a subject different from its document's.
        ForeignKeyConstraint(
            ["document_id", "subject_id"],
            ["documents.id", "documents.subject_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("state IN ('draft', 'published')", name="state_known"),
        CheckConstraint(
            rf"text ~ '\S' AND char_length(text) <= {QUESTION_MAX_LENGTH}", name="text_length"
        ),
        CheckConstraint(f"cardinality(options) = {OPTION_COUNT}", name="option_count"),
        CheckConstraint(
            f"correct_option >= 0 AND correct_option < {OPTION_COUNT}", name="correct_option_range"
        ),
        CheckConstraint(
            rf"explanation ~ '\S' AND char_length(explanation) <= {EXPLANATION_MAX_LENGTH}",
            name="explanation_length",
        ),
        CheckConstraint("revision >= 1", name="revision_positive"),
        CheckConstraint(
            "num_nulls(topic_title, topic_start_page, topic_end_page) IN (0, 3) "
            "AND topic_end_page >= topic_start_page",
            name="topic_snapshot",
        ),
        Index(None, "document_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    text: Mapped[str] = mapped_column(String, nullable=False)
    options: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    correct_option: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    explanation: Mapped[str] = mapped_column(String, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    # A snapshot of the topic it was generated from, not a reference: replacing the topics of a
    # document replaces their rows.
    topic_title: Mapped[str | None] = mapped_column(String(200))
    topic_start_page: Mapped[int | None] = mapped_column(Integer)
    topic_end_page: Mapped[int | None] = mapped_column(Integer)
    # The time of the row, not of the transaction: the drafts of one generation keep their order.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.clock_timestamp()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.clock_timestamp()
    )


class PracticeQuestionSource(Base):
    """A fragment a question rests on. The fragments of a ready document only go with it."""

    __tablename__ = "practice_question_sources"
    __table_args__ = (Index(None, "chunk_id"),)

    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("practice_questions.id", ondelete="CASCADE"),
        primary_key=True,
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("document_chunks.id", ondelete="CASCADE"),
        primary_key=True,
    )
    page_number: Mapped[int | None] = mapped_column(Integer)
