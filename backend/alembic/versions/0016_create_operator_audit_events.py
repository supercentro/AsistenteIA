"""Create `operator_audit_events`.

Change `operator-audit-and-cli-guard`, PR-2 (TD-100). One row per committed write of the CLI
database role: identifiers, column names and counts, never a value. The table is all this
migration creates. The functions and triggers that fill it and guard `users` depend on the role
names, so `db-grants` installs them (`app/db_admin/guards.py`).

The downgrade drops those objects by their names and then the table: **the records are lost**, so
it needs the owner's authorisation and a rehearsal on a disposable copy.

Revision ID: 0016
Revises: 0015
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_GUARD_FUNCTIONS = ("operator_guard_users", "operator_audit_users", "operator_audit_usage_purge")


def upgrade() -> None:
    op.create_table(
        "operator_audit_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            # The time of the write, not of the transaction: a long transaction cannot backdate it.
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.Column("db_role", sa.String(length=63), nullable=False),
        sa.Column("operation", sa.String(length=16), nullable=False),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("account_role", sa.String(length=16), nullable=True),
        sa.Column("changed_columns", postgresql.ARRAY(sa.String(length=63)), nullable=True),
        sa.Column("row_count", sa.BigInteger(), nullable=True),
        sa.CheckConstraint(
            "operation IN ('insert', 'update', 'purge_usage', 'purge_audit')",
            name=op.f("ck_operator_audit_events_operation_known"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_operator_audit_events")),
    )
    op.create_index(
        op.f("ix_operator_audit_events_occurred_at"), "operator_audit_events", ["occurred_at"]
    )


def downgrade() -> None:
    for name in _GUARD_FUNCTIONS:  # CASCADE drops only their triggers
        op.execute(f"DROP FUNCTION IF EXISTS public.{name}() CASCADE")
    op.drop_table("operator_audit_events")
