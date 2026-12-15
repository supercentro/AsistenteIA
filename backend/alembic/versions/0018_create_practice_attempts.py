"""Create the saved practice of students.

Change `practice-assessment`. Two new tables; nothing existing changes. The downgrade drops them:
**every saved attempt is lost**, so on a database with data it needs the owner's authorisation.

Revision ID: 0018
Revises: 0017
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_UUID = postgresql.UUID(as_uuid=True)
_ATTEMPTS = "practice_attempts"
_ANSWERS = "practice_attempt_answers"


def _check(name: str, condition: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(condition, name=op.f(f"ck_{_ANSWERS}_{name}"))


def upgrade() -> None:
    op.create_table(
        _ATTEMPTS,
        sa.Column("id", _UUID, server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("student_id", _UUID, nullable=False),
        sa.Column("subject_id", _UUID, nullable=False),
        sa.Column("document_id", _UUID, nullable=False),
        sa.Column("attempt_key", _UUID, nullable=False),
        sa.Column("policy_version", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.id"],
            name=op.f("fk_practice_attempts_student_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["document_id", "subject_id"],
            ["documents.id", "documents.subject_id"],
            name=op.f("fk_practice_attempts_document_id_documents"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_practice_attempts")),
        sa.UniqueConstraint(
            "student_id", "attempt_key", name=op.f("uq_practice_attempts_student_id")
        ),
    )
    op.create_index(
        op.f("ix_practice_attempts_student_id"),
        _ATTEMPTS,
        ["student_id", "subject_id", "created_at"],
    )
    op.create_index(op.f("ix_practice_attempts_document_id"), _ATTEMPTS, ["document_id"])

    op.create_table(
        _ANSWERS,
        sa.Column("attempt_id", _UUID, nullable=False),
        sa.Column("position", sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column("question_id", _UUID, nullable=False),
        sa.Column("question_revision", sa.Integer(), nullable=False),
        sa.Column("selected_option", sa.SmallInteger(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("topic_title", sa.String(length=200), nullable=True),
        sa.Column("topic_start_page", sa.Integer(), nullable=True),
        sa.Column("topic_end_page", sa.Integer(), nullable=True),
        _check("position_range", "position >= 0 AND position < 100"),
        _check("revision_positive", "question_revision >= 1"),
        _check("option_range", "selected_option >= 0 AND selected_option < 4"),
        _check(
            "topic_snapshot",
            "num_nulls(topic_title, topic_start_page, topic_end_page) IN (0, 3) "
            "AND topic_end_page >= topic_start_page",
        ),
        sa.ForeignKeyConstraint(
            ["attempt_id"],
            ["practice_attempts.id"],
            name=op.f("fk_practice_attempt_answers_attempt_id_practice_attempts"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("attempt_id", "position", name=op.f("pk_practice_attempt_answers")),
        sa.UniqueConstraint(
            "attempt_id", "question_id", name=op.f("uq_practice_attempt_answers_attempt_id")
        ),
    )


def downgrade() -> None:
    op.drop_table(_ANSWERS)
    op.drop_table(_ATTEMPTS)
