"""Add the value `admin` to `user_role`.

Change `admin-role`. Only the type changes: no table, row or privilege. The new value is not used
in this migration, which PostgreSQL would refuse inside its transaction.

`downgrade` refuses while an administrator account exists, instead of deleting it or turning it
into another role, and otherwise rebuilds the type with the two earlier values.

Revision ID: 0013
Revises: 0012
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TYPE user_role ADD VALUE 'admin'")


def downgrade() -> None:
    # Locked before the check, so no account can appear between it and the change of the column.
    op.execute("LOCK TABLE users IN ACCESS EXCLUSIVE MODE")
    admins = op.get_bind().execute(
        sa.text("SELECT count(*) FROM users WHERE role::text = 'admin'")
    )
    if admins.scalar_one():
        raise RuntimeError(
            "downgrade refused: there are administrator accounts; delete them first"
        )
    op.execute("ALTER TYPE user_role RENAME TO user_role_with_admin")
    op.execute("CREATE TYPE user_role AS ENUM ('teacher', 'student')")
    op.execute("ALTER TABLE users ALTER COLUMN role DROP DEFAULT")
    op.execute("ALTER TABLE users ALTER COLUMN role TYPE user_role USING role::text::user_role")
    op.execute("ALTER TABLE users ALTER COLUMN role SET DEFAULT 'student'")
    op.execute("DROP TYPE user_role_with_admin")
