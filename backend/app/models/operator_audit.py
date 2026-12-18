"""One row per committed write of the CLI database role. See docs/data-model.md.

Change `operator-audit-and-cli-guard`. The rows are written by database triggers and by
`db-audit-purge`, never by the application: no runtime role has any privilege on the table. They
hold identifiers, column names and counts, never a value. `account_id` has no foreign key, so a
record survives the account.
"""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, Index, String, func, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class OperatorAuditEvent(Base):
    __tablename__ = "operator_audit_events"
    __table_args__ = (
        CheckConstraint(
            "operation IN ('insert', 'update', 'purge_usage', 'purge_audit', "
            "'eligibility_add', 'eligibility_del')",
            name="operation_known",
        ),
        Index(None, "occurred_at"),  # the purge reads by time
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.clock_timestamp()
    )
    db_role: Mapped[str] = mapped_column(String(63), nullable=False)
    operation: Mapped[str] = mapped_column(String(16), nullable=False)
    account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    account_role: Mapped[str | None] = mapped_column(String(16))
    changed_columns: Mapped[list[str] | None] = mapped_column(ARRAY(String(63)))
    row_count: Mapped[int | None] = mapped_column(BigInteger)
