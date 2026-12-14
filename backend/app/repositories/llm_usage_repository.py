"""Reads and writes of `llm_usage_events` (change `llm-usage-metering`).

The application only calls `add`; `list_since` and `delete_before` are used by the administrative
commands under the command-line role.
"""

import uuid
from dataclasses import asdict, dataclass, fields
from datetime import datetime
from typing import Any, cast

from sqlalchemy import delete, select, text
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from app.models.llm_usage import LLMUsageEvent


@dataclass(frozen=True)
class UsageFigures:
    """The figures of one model call, without its identifier: what the dashboard may read."""

    occurred_at: datetime
    model: str
    backend: str
    outcome: str
    http_status: int | None
    attempts: int | None
    latency_ms: int
    input_tokens: int | None
    output_tokens: int | None
    reasoning_tokens: int | None
    cached_tokens: int | None
    purpose: str = "chat"


@dataclass(frozen=True, kw_only=True)
class UsageRecord(UsageFigures):
    """Everything that is kept about one model call: no content, no person."""

    id: uuid.UUID


class LLMUsageRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, record: UsageRecord) -> None:
        # The answer is waiting for this write. This bounds the statement only: waiting for a
        # pooled connection or for a new one has its own, longer limits (TD-094).
        self._session.execute(text("SET LOCAL statement_timeout = '2s'"))
        # Written out so that nothing is returned: adding a record needs no read of it.
        self._session.execute(
            text(
                "INSERT INTO llm_usage_events (id, occurred_at, model, backend, outcome, "
                "http_status, attempts, latency_ms, input_tokens, output_tokens, "
                "reasoning_tokens, cached_tokens, purpose) VALUES (:id, :occurred_at, :model, "
                ":backend, "
                ":outcome, :http_status, :attempts, :latency_ms, :input_tokens, "
                ":output_tokens, :reasoning_tokens, :cached_tokens, :purpose)"
            ),
            asdict(record),
        )

    def list_since(self, since: datetime) -> list[UsageRecord]:
        statement = (
            select(LLMUsageEvent)
            .where(LLMUsageEvent.occurred_at >= since)
            .order_by(LLMUsageEvent.occurred_at)
        )
        names = [field.name for field in fields(UsageRecord)]
        return [
            UsageRecord(**{name: getattr(row, name) for name in names})
            for row in self._session.execute(statement).scalars()
        ]

    def list_figures(self, since: datetime) -> list[UsageFigures]:
        """The records from `since`, for the aggregates of the API (change `llm-usage-dashboard`).

        The application role holds `SELECT` on exactly these columns, not on `id`.
        """
        self._session.execute(text("SET LOCAL statement_timeout = '5s'"))
        statement = select(
            LLMUsageEvent.occurred_at,
            LLMUsageEvent.model,
            LLMUsageEvent.backend,
            LLMUsageEvent.outcome,
            LLMUsageEvent.http_status,
            LLMUsageEvent.attempts,
            LLMUsageEvent.latency_ms,
            LLMUsageEvent.input_tokens,
            LLMUsageEvent.output_tokens,
            LLMUsageEvent.reasoning_tokens,
            LLMUsageEvent.cached_tokens,
            LLMUsageEvent.purpose,
        ).where(LLMUsageEvent.occurred_at >= since)
        return [UsageFigures(**row._asdict()) for row in self._session.execute(statement)]

    def delete_before(self, cutoff: datetime) -> int:
        result = self._session.execute(
            delete(LLMUsageEvent).where(LLMUsageEvent.occurred_at < cutoff)
        )
        return cast(CursorResult[Any], result).rowcount
