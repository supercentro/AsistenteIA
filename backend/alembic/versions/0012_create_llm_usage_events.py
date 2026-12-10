"""Create llm_usage_events.

Change `llm-usage-metering`. One new table of operational figures about model calls, with no
content and no reference to any other table. The privileges are not here: `db-migrate` applies the
matrix of `app/db_privileges.py` afterwards. `downgrade` drops only this table, with its rows.

Revision ID: 0012
Revises: 0011
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "llm_usage_events"
NON_NEGATIVE = (
    "attempts",
    "latency_ms",
    "input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "cached_tokens",
)


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("backend", sa.String(length=16), nullable=False),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("http_status", sa.SmallInteger(), nullable=True),
        sa.Column("attempts", sa.SmallInteger(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("reasoning_tokens", sa.Integer(), nullable=True),
        sa.Column("cached_tokens", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "backend IN ('gemini', 'fake')", name=op.f("ck_llm_usage_events_backend_known")
        ),
        sa.CheckConstraint(
            "outcome IN ('success', 'blocked', 'empty', 'timeout', 'provider_error')",
            name=op.f("ck_llm_usage_events_outcome_known"),
        ),
        *(
            sa.CheckConstraint(
                f"{name} >= 0", name=op.f(f"ck_llm_usage_events_{name}_not_negative")
            )
            for name in NON_NEGATIVE
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_llm_usage_events")),
    )
    op.create_index(op.f("ix_llm_usage_events_occurred_at"), TABLE, ["occurred_at"])


def downgrade() -> None:
    op.drop_index(op.f("ix_llm_usage_events_occurred_at"), table_name=TABLE)
    op.drop_table(TABLE)
