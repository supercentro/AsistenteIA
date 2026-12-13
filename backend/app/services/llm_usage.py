"""Measurement of one model call (change `llm-usage-metering`).

Measuring never changes the call: the same answer or the same error comes out, and a failure to
record is logged with a fixed message and ignored. Nothing of the request or of the answer is kept.
"""

import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import LLMBlockedError
from app.repositories.llm_usage_repository import LLMUsageRepository, UsageRecord

__all__ = ["CallReport", "UsageRecord", "metered", "save_usage"]

logger = logging.getLogger(__name__)

_MODEL_NAME = re.compile(r"[A-Za-z0-9._/:-]{1,100}")
_MAX_FIGURE = 2_000_000_000


def _figure(value: object) -> int | None:
    """A token count of the provider, or unknown: never guessed, never negative."""
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= _MAX_FIGURE:
        return None
    return value


def _detail(usage: dict[str, object], group: str, name: str) -> int | None:
    details = usage.get(group)
    return _figure(details.get(name)) if isinstance(details, dict) else None


@dataclass
class CallReport:
    """What the model service learns about its single call. One instance per request."""

    model: str | None = None
    outcome: str | None = None
    http_status: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    reasoning_tokens: int | None = None
    cached_tokens: int | None = None
    requests_seen: int = 0

    @property
    def attempts(self) -> int | None:
        """HTTP requests made, the library's retries included; unknown if none was counted."""
        return self.requests_seen or None

    async def count_request(self, request: object) -> None:
        """Request hook of the HTTP client. It only counts: the request is not looked at."""
        self.requests_seen += 1

    def observe(self, response: object) -> None:
        metadata = getattr(response, "response_metadata", None)
        if isinstance(metadata, dict):
            name = metadata.get("model_name")
            if isinstance(name, str) and _MODEL_NAME.fullmatch(name):
                self.model = name
        usage = getattr(response, "usage_metadata", None)
        if not isinstance(usage, dict):
            return
        self.input_tokens = _figure(usage.get("input_tokens"))
        self.output_tokens = _figure(usage.get("output_tokens"))
        self.reasoning_tokens = _detail(usage, "output_token_details", "reasoning")
        self.cached_tokens = _detail(usage, "input_token_details", "cache_read")


async def metered(
    generate: Callable[[], Awaitable[str]],
    *,
    llm: object,
    sink: Callable[[UsageRecord], None],
    model: str,
    backend: str,
    purpose: str = "chat",
) -> str:
    """Run one model call and hand one record of it to `sink`. A cancelled request leaves none."""
    call_id = uuid.uuid4()
    started = time.perf_counter()

    async def record(default_outcome: str) -> None:
        try:
            report = getattr(llm, "report", None) or CallReport()
            item = UsageRecord(
                id=call_id,
                # To the hour, so that a row is hard to match with one student's message.
                occurred_at=datetime.now(UTC).replace(minute=0, second=0, microsecond=0),
                model=report.model or model[:100],
                backend=backend,
                outcome=report.outcome or default_outcome,
                http_status=report.http_status,
                attempts=report.attempts,
                latency_ms=int((time.perf_counter() - started) * 1000),
                input_tokens=report.input_tokens,
                output_tokens=report.output_tokens,
                reasoning_tokens=report.reasoning_tokens,
                cached_tokens=report.cached_tokens,
                purpose=purpose,
            )
            await run_in_threadpool(sink, item)
        except Exception:  # noqa: BLE001 - measuring never fails the chat; no detail is logged
            logger.warning("llm usage not recorded")

    try:
        answer = await generate()
    except Exception as error:
        await record("blocked" if isinstance(error, LLMBlockedError) else "provider_error")
        raise
    await record("success")
    return answer


def save_usage(factory: sessionmaker[Session], item: UsageRecord) -> None:
    """Write one record in a short transaction of its own."""
    session = factory()
    try:
        LLMUsageRepository(session).add(item)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
