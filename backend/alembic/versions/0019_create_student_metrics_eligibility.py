"""Create `student_metrics_eligibility`.

Change `activity-student-eligibility` (finding F8, TD-071). One table: a row means that the operator
approved a student account for the aggregates a teacher reads. The two audit operations of the
table are added to the check of `operator_audit_events`; the privileges and the audit trigger are
installed by `db-grants`, as for the earlier tables.

The downgrade drops the table and its trigger function, deletes the audit rows of the two new
operations (they describe a table that no longer exists) and restores the narrower check. **Every
approval is lost**, so on a database with data it needs the owner's authorisation. Running the
code of the previous version against this schema counts every account again, which reopens F8.

Revision ID: 0019
Revises: 0018
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CHECK = "ck_operator_audit_events_operation_known"  # written with op.f: already complete
_BEFORE = "operation IN ('insert', 'update', 'purge_usage', 'purge_audit')"
_AFTER = (
    "operation IN ('insert', 'update', 'purge_usage', 'purge_audit', "
    "'eligibility_add', 'eligibility_del')"
)


def upgrade() -> None:
    op.create_table(
        "student_metrics_eligibility",
        sa.Column("student_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "approved_at",
            sa.DateTime(timezone=True),
            # The time of the write, not of the transaction: a long transaction cannot backdate it.
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.id"],
            name=op.f("fk_student_metrics_eligibility_student_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("student_id", name=op.f("pk_student_metrics_eligibility")),
    )
    op.drop_constraint(op.f(_CHECK), "operator_audit_events", type_="check")
    op.create_check_constraint(op.f(_CHECK), "operator_audit_events", _AFTER)


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS public.operator_audit_eligibility() CASCADE")
    op.drop_table("student_metrics_eligibility")
    op.execute(
        "DELETE FROM operator_audit_events "
        "WHERE operation IN ('eligibility_add', 'eligibility_del')"
    )
    op.drop_constraint(op.f(_CHECK), "operator_audit_events", type_="check")
    op.create_check_constraint(op.f(_CHECK), "operator_audit_events", _BEFORE)
