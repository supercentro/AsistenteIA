"""Add users.consent_withdrawn_at and users.consent_withdrawn_version.

Change `personal-data-erasure` (decision B2). A withdrawal moves the accepted version to
`consent_withdrawn_version` and empties `consent_version`, so code that only compares the accepted
version with the current one, including the release before this migration, refuses the user.

The downgrade drops the two columns and nothing else: withdrawn users stay without an accepted
version, and the evidence of the withdrawal is lost unless it was exported first
(docs/development_guide.md). The privileges are not here: `db-migrate` applies the matrix of
`app/db_privileges.py` afterwards.

Revision ID: 0010
Revises: 0009
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("consent_withdrawn_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "users", sa.Column("consent_withdrawn_version", sa.String(length=20), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("users", "consent_withdrawn_version")
    op.drop_column("users", "consent_withdrawn_at")
