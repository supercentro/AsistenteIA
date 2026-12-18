"""Eligibility of a student for the aggregates a teacher reads. See docs/data-model.md.

Change `activity-student-eligibility` (finding F8, TD-071). A row means that the operator approved
the account as a real student whose activity may count in the aggregates of a teacher; revoking
deletes the row. Only the operator command-line role writes it, and nothing served over HTTP
returns it. The row follows the account: it is erased with it.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StudentMetricsEligibility(Base):
    __tablename__ = "student_metrics_eligibility"

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # The database clock at the time of the write: counting starts here (design D6).
    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.clock_timestamp()
    )
