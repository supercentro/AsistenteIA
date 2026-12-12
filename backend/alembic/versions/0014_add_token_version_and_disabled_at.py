"""Add `users.token_version` and `users.disabled_at`.

Change `admin-security`, PR-1 (decisions AS-4 and AS-7). `token_version` is carried by every access
token and compared with the row on each request, so a logout, a password reset or a disabling
refuses the tokens issued before it. `disabled_at` is the reversible state of an account that the
operator disabled. Existing rows get version zero and no disabled state, so nothing changes for
them, and a token issued before this migration (without the claim) counts as version zero.

The downgrade drops the two columns and nothing else. The privileges are not here: `db-migrate`
applies the matrix of `app/db_privileges.py` afterwards.

Revision ID: 0014
Revises: 0013
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("token_version", sa.BigInteger(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column("users", sa.Column("disabled_at", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(
        op.f("ck_users_token_version_non_negative"), "users", "token_version >= 0"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_users_token_version_non_negative"), "users", type_="check")
    op.drop_column("users", "disabled_at")
    op.drop_column("users", "token_version")
