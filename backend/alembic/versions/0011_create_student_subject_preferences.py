"""Create student_subject_preferences.

Change `student-learning-profile`. One new table: the explanation preferences a student chose for a
subject, from closed sets (`answer_length`, `explanation_style`). No existing table changes. The
privileges are not here: `db-migrate` applies the matrix of `app/db_privileges.py` afterwards.

The migration and its grants come BEFORE the code that uses them, whether the capability is
switched on or off: the removal of an enrolment deletes the student's row of that subject, so it
needs the table and the `DELETE` privilege (docs/development_guide.md).

`downgrade` drops only this table, with its rows; it holds nothing else.

Revision ID: 0011
Revises: 0010
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "student_subject_preferences",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("student_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("subject_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("answer_length", sa.String(length=16), nullable=True),
        sa.Column("explanation_style", sa.String(length=16), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint(
            "answer_length IN ('brief', 'detailed')",
            name=op.f("ck_student_subject_preferences_answer_length_known"),
        ),
        sa.CheckConstraint(
            "explanation_style IN ('step_by_step', 'with_examples')",
            name=op.f("ck_student_subject_preferences_explanation_style_known"),
        ),
        sa.CheckConstraint(
            "answer_length IS NOT NULL OR explanation_style IS NOT NULL",
            name=op.f("ck_student_subject_preferences_not_all_null"),
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.id"],
            name=op.f("fk_student_subject_preferences_student_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.id"],
            name=op.f("fk_student_subject_preferences_subject_id_subjects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_subject_preferences")),
        sa.UniqueConstraint(
            "student_id", "subject_id", name=op.f("uq_student_subject_preferences_student_id")
        ),
    )
    op.create_index(
        op.f("ix_student_subject_preferences_subject_id"),
        "student_subject_preferences",
        ["subject_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_student_subject_preferences_subject_id"), table_name="student_subject_preferences"
    )
    op.drop_table("student_subject_preferences")
