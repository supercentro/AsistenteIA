"""Create the practice questions and the purpose of a metered model call.

Change `practice-question-bank`. Two tables and one column; no existing row changes, apart from
taking the default `chat` as its purpose. The downgrade drops them: **the questions and the
purposes are lost**, so on a database with data it needs the owner's authorisation.

Revision ID: 0017
Revises: 0016
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_UUID = postgresql.UUID(as_uuid=True)
_QUESTIONS = "practice_questions"
_SOURCES = "practice_question_sources"


def _check(name: str, condition: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(condition, name=op.f(f"ck_{_QUESTIONS}_{name}"))


def _timestamp(name: str) -> sa.Column[object]:
    # The time of the row, not of the transaction: the drafts of one generation keep their order.
    return sa.Column(
        name,
        sa.DateTime(timezone=True),
        server_default=sa.text("clock_timestamp()"),
        nullable=False,
    )


def upgrade() -> None:
    op.create_table(
        _QUESTIONS,
        sa.Column("id", _UUID, server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("subject_id", _UUID, nullable=False),
        sa.Column("document_id", _UUID, nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("text", sa.String(), nullable=False),
        sa.Column("options", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("correct_option", sa.SmallInteger(), nullable=False),
        sa.Column("explanation", sa.String(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("topic_title", sa.String(length=200), nullable=True),
        sa.Column("topic_start_page", sa.Integer(), nullable=True),
        sa.Column("topic_end_page", sa.Integer(), nullable=True),
        _timestamp("created_at"),
        _timestamp("updated_at"),
        _check("state_known", "state IN ('draft', 'published')"),
        _check("text_length", r"text ~ '\S' AND char_length(text) <= 500"),
        _check("option_count", "cardinality(options) = 4"),
        _check("correct_option_range", "correct_option >= 0 AND correct_option < 4"),
        _check("explanation_length", r"explanation ~ '\S' AND char_length(explanation) <= 1000"),
        _check("revision_positive", "revision >= 1"),
        _check(
            "topic_snapshot",
            "num_nulls(topic_title, topic_start_page, topic_end_page) IN (0, 3) "
            "AND topic_end_page >= topic_start_page",
        ),
        sa.ForeignKeyConstraint(
            ["document_id", "subject_id"],
            ["documents.id", "documents.subject_id"],
            name=op.f("fk_practice_questions_document_id_documents"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_practice_questions")),
    )
    op.create_index(op.f("ix_practice_questions_document_id"), _QUESTIONS, ["document_id"])

    op.create_table(
        _SOURCES,
        sa.Column("question_id", _UUID, nullable=False),
        sa.Column("chunk_id", _UUID, nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["practice_questions.id"],
            name=op.f("fk_practice_question_sources_question_id_practice_questions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["chunk_id"],
            ["document_chunks.id"],
            name=op.f("fk_practice_question_sources_chunk_id_document_chunks"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "question_id", "chunk_id", name=op.f("pk_practice_question_sources")
        ),
    )
    op.create_index(op.f("ix_practice_question_sources_chunk_id"), _SOURCES, ["chunk_id"])

    op.add_column(
        "llm_usage_events",
        sa.Column("purpose", sa.String(length=16), server_default=sa.text("'chat'"), nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_llm_usage_events_purpose_known"),
        "llm_usage_events",
        "purpose IN ('chat', 'practice')",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_llm_usage_events_purpose_known"), "llm_usage_events")
    op.drop_column("llm_usage_events", "purpose")
    op.drop_table(_SOURCES)
    op.drop_table(_QUESTIONS)
