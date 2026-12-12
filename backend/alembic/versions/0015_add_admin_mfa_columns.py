"""Add the second-factor columns of `users`.

Change `admin-security`, PR-2 (decisions AS-3, AS-5 and AS-8). The secret of an account is derived
from `MFA_MASTER_KEY`, the account and `mfa_generation`; nothing secret is stored. `mfa_generation`
is NULL while an account was never enrolled, positive while enrolled and negative after a reset
(its absolute value is the last generation, so a later enrollment never reuses a secret).
`mfa_last_step` is the last accepted time step (replay), `mfa_failed_count` and `mfa_locked_until`
are the per-account brute-force limit. Existing rows are unchanged: nobody is enrolled.

The downgrade drops the four columns and nothing else. The privileges are applied by `db-migrate`
from `app/db_privileges.py`.

Revision ID: 0015
Revises: 0014
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("mfa_generation", sa.Integer(), nullable=True))
    op.add_column("users", sa.Column("mfa_last_step", sa.BigInteger(), nullable=True))
    op.add_column(
        "users",
        sa.Column("mfa_failed_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column("users", sa.Column("mfa_locked_until", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(
        op.f("ck_users_mfa_failed_count_non_negative"), "users", "mfa_failed_count >= 0"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_users_mfa_failed_count_non_negative"), "users", type_="check")
    op.drop_column("users", "mfa_locked_until")
    op.drop_column("users", "mfa_failed_count")
    op.drop_column("users", "mfa_last_step")
    op.drop_column("users", "mfa_generation")
