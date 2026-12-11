"""The figures of the usage dashboard (change `llm-usage-dashboard`).

It shares prices, cost and budget with `llm-usage-report`, so both give the same figures. Totals
and days count the calls to the provider; the fake model is listed in the rows and counted apart.
"""

from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, replace
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal, Protocol, cast

from app.core.errors import InvalidUsageRangeError
from app.core.llm_prices import Price
from app.repositories.llm_usage_repository import UsageFigures
from app.schemas.llm_usage import (
    LlmUsageResponse,
    UsageBudget,
    UsageDay,
    UsageErrors,
    UsageModelDay,
    UsageTotals,
)
from app.services.llm_usage_report import (
    BudgetState,
    BudgetStatus,
    build_report,
    estimated_cost,
    is_measured,
    utc_day,
)

DEFAULT_DAYS = 30


class UsageReader(Protocol):
    def list_figures(self, since: datetime) -> list[UsageFigures]: ...


def _utc_today() -> date:
    return datetime.now(UTC).date()


def _known(values: Sequence[int | None]) -> int | None:
    known = [value for value in values if value is not None]
    return sum(known) if known else None


def _totals(records: Sequence[UsageFigures], prices: Mapping[str, Price]) -> UsageTotals:
    outcomes = Counter(record.outcome for record in records)
    priced = [r for r in records if r.backend == "gemini" and r.model in prices and is_measured(r)]
    latencies = [record.latency_ms for record in records]
    return UsageTotals(
        calls=len(records),
        failures=len(records) - outcomes["success"],
        errors=UsageErrors(
            blocked=outcomes["blocked"],
            empty=outcomes["empty"],
            timeout=outcomes["timeout"],
            provider_error=outcomes["provider_error"],
        ),
        retries=_known([None if r.attempts is None else max(r.attempts - 1, 0) for r in records]),
        calls_without_attempts=sum(r.attempts is None for r in records),
        input_tokens=_known([r.input_tokens for r in records]),
        output_tokens=_known([r.output_tokens for r in records]),
        calls_without_tokens=sum(not is_measured(r) for r in records),
        estimated_cost_usd=(
            sum(estimated_cost(r, prices[r.model]) for r in priced) if priced else None
        ),
        calls_without_cost=len(records) - len(priced),
        latency_avg_ms=round(sum(latencies) / len(latencies)) if latencies else None,
        latency_max_ms=max(latencies, default=None),
    )


def _while_not_recording(budget: BudgetStatus) -> BudgetStatus:
    """With metering off the current calls leave no row: a limit can be passed, never respected."""

    def state(value: BudgetState) -> BudgetState:
        return "cannot_be_checked" if value == "within" else value

    return replace(
        budget,
        daily_status=state(budget.daily_status),
        monthly_status=state(budget.monthly_status),
        month_cost_usd=budget.month_cost_usd or None,
    )


class UsageDashboardService:
    def __init__(
        self,
        records: UsageReader,
        *,
        prices: Mapping[str, Price],
        retention_days: int,
        daily_attempts_limit: int | None,
        monthly_cost_limit_usd: float | None,
        recording: bool,
        today: Callable[[], date] = _utc_today,
    ) -> None:
        self._records = records
        self._prices = prices
        self._retention_days = retention_days
        self._daily_attempts_limit = daily_attempts_limit
        self._monthly_cost_limit_usd = monthly_cost_limit_usd
        self._recording = recording
        self._today = today

    def get(self, first: date | None, last: date | None, model: str | None) -> LlmUsageResponse:
        today = self._today()
        earliest = today - timedelta(days=self._retention_days - 1)
        last_day = last or today
        # Checked first: the default start is computed from the end, which must be sane.
        if not earliest <= last_day <= today:
            raise InvalidUsageRangeError()
        first_day = first or max(earliest, last_day - timedelta(days=DEFAULT_DAYS - 1))
        if not earliest <= first_day <= last_day:
            raise InvalidUsageRangeError()

        # The monthly limit needs the whole month, whatever is shown.
        since = min(earliest, today.replace(day=1))
        records = self._records.list_figures(datetime.combine(since, time(), UTC))
        budget = build_report(
            records,
            self._prices,
            today=today,
            daily_attempts_limit=self._daily_attempts_limit,
            monthly_cost_limit_usd=self._monthly_cost_limit_usd,
        ).budget
        if not self._recording:
            budget = _while_not_recording(budget)

        selected = [
            r
            for r in records
            if first_day <= utc_day(r) <= last_day and (model is None or r.model == model)
        ]
        by_day: dict[date, list[UsageFigures]] = defaultdict(list)
        by_row: dict[tuple[date, str, str], list[UsageFigures]] = defaultdict(list)
        for record in selected:
            by_row[(utc_day(record), record.model, record.backend)].append(record)
            if record.backend == "gemini":
                by_day[utc_day(record)].append(record)
        provider = [r for r in selected if r.backend == "gemini"]

        return LlmUsageResponse(
            first_day=first_day,
            last_day=last_day,
            model=model,
            retention_days=self._retention_days,
            recording=self._recording,
            models=sorted({r.model for r in records if utc_day(r) >= earliest}),
            fake_model_calls=len(selected) - len(provider),
            totals=_totals(provider, self._prices),
            days=[
                UsageDay(day=day, **_totals(items, self._prices).model_dump())
                for day, items in sorted(by_day.items())
            ],
            rows=[
                UsageModelDay(
                    day=day,
                    model=name,
                    backend=cast(Literal["gemini", "fake"], backend),
                    **_totals(items, self._prices).model_dump(),
                )
                for (day, name, backend), items in sorted(by_row.items())
            ],
            budget=UsageBudget(**asdict(budget)),
        )
