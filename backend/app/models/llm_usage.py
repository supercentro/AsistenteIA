"""One row per model call, for operational consumption figures. See docs/data-model.md.

Change `llm-usage-metering`. The row holds no content and no reference to a person, subject,
conversation or message; the time is stored truncated to the hour. The application supplies every
value; only `purpose` has a server default. Its role inserts, and reads every column but `id`
(change `llm-usage-dashboard`); it never updates or deletes.
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, SmallInteger, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

_NON_NEGATIVE = (
    "attempts",
    "latency_ms",
    "input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "cached_tokens",
)


class LLMUsageEvent(Base):
    __tablename__ = "llm_usage_events"
    __table_args__ = (
        CheckConstraint("backend IN ('gemini', 'fake')", name="backend_known"),
        CheckConstraint(
            "outcome IN ('success', 'blocked', 'empty', 'timeout', 'provider_error')",
            name="outcome_known",
        ),
        *(CheckConstraint(f"{name} >= 0", name=f"{name}_not_negative") for name in _NON_NEGATIVE),
        CheckConstraint("purpose IN ('chat', 'practice')", name="purpose_known"),
        Index(None, "occurred_at"),  # the report and the purge read by time
    )
    __mapper_args__ = {"eager_defaults": False}

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    backend: Mapped[str] = mapped_column(String(16), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    http_status: Mapped[int | None] = mapped_column(SmallInteger)
    attempts: Mapped[int | None] = mapped_column(SmallInteger)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    reasoning_tokens: Mapped[int | None] = mapped_column(Integer)
    cached_tokens: Mapped[int | None] = mapped_column(Integer)
    # What the call was made for (change `practice-question-bank`). The default is for the rows
    # written before the column existed.
    purpose: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'chat'"))
