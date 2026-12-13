"""Totals, estimated cost and budget thresholds (change `llm-usage-metering`). Pure functions.

Cost is an estimate from configured prices, not a bill: calls without token figures are not
priced, cached tokens are priced as ordinary input, and the provider's console is the authority.
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date
from typing import Literal

from app.core.llm_prices import Price as Price
from app.core.llm_prices import parse_prices as parse_prices
from app.repositories.llm_usage_repository import UsageFigures

BudgetState = Literal["within", "passed", "not_configured", "cannot_be_checked"]


@dataclass(frozen=True)
class BudgetStatus:
    """The two configured limits against today and the current month; amounts are lower bounds."""

    day: date
    requests_today: int
    requests_today_uncounted: int
    daily_requests_limit: int | None
    daily_status: BudgetState
    month_start: date
    month_cost_usd: float | None
    month_calls_without_cost: int
    monthly_cost_limit_usd: float | None
    monthly_status: BudgetState


@dataclass(frozen=True)
class UsageRow:
    day: date
    model: str
    backend: str
    calls: int
    failures: int
    attempts: int
    calls_without_attempts: int
    latency_avg_ms: int
    latency_max_ms: int
    input_tokens: int
    output_tokens: int
    unmeasured_calls: int
    estimated_cost_usd: float | None
    purpose: str | None = None


@dataclass(frozen=True)
class UsageReport:
    rows: list[UsageRow]
    breaches: list[str]
    notes: list[str]
    budget: BudgetStatus


def is_measured(record: UsageFigures) -> bool:
    return record.input_tokens is not None or record.output_tokens is not None


def estimated_cost(record: UsageFigures, price: Price) -> float:
    return (
        (record.input_tokens or 0) * price.input_per_million
        + (record.output_tokens or 0) * price.output_per_million
    ) / 1_000_000


def utc_day(record: UsageFigures) -> date:
    return record.occurred_at.astimezone(UTC).date()


def build_report(
    records: Sequence[UsageFigures],
    prices: Mapping[str, Price],
    *,
    today: date,
    daily_attempts_limit: int | None = None,
    monthly_cost_limit_usd: float | None = None,
    by_purpose: bool = False,
) -> UsageReport:
    # `by_purpose` splits each row by what the calls were made for (change
    # `practice-question-bank`); the dashboard keeps one row per day, model and backend.
    groups: dict[tuple[date, str, str, str], list[UsageFigures]] = defaultdict(list)
    for record in records:
        purpose = record.purpose if by_purpose else ""
        groups[(utc_day(record), record.model, record.backend, purpose)].append(record)
    rows = []
    for (day, model, backend, purpose), items in sorted(groups.items()):
        # The fake model reaches no provider: its rows are shown, never priced or counted.
        price = prices.get(model) if backend == "gemini" else None
        measured = [item for item in items if is_measured(item)]
        cost = sum(estimated_cost(item, price) for item in measured) if price and measured else None
        rows.append(
            UsageRow(
                day=day,
                model=model,
                backend=backend,
                calls=len(items),
                failures=sum(item.outcome != "success" for item in items),
                attempts=sum(item.attempts or 0 for item in items),
                calls_without_attempts=sum(item.attempts is None for item in items),
                latency_avg_ms=round(sum(item.latency_ms for item in items) / len(items)),
                latency_max_ms=max(item.latency_ms for item in items),
                input_tokens=sum(item.input_tokens or 0 for item in measured),
                output_tokens=sum(item.output_tokens or 0 for item in measured),
                unmeasured_calls=len(items) - len(measured),
                estimated_cost_usd=cost,
                purpose=purpose or None,
            )
        )
    real = [r for r in records if r.backend == "gemini"]
    unpriced = sorted({r.model for r in real if r.model not in prices})
    notes = [f"no price configured for model {name}: its cost is unknown" for name in unpriced]
    breaches = []
    # A call whose requests were not counted made at least one. The day is the UTC day.
    requests = sum(r.attempts or 1 for r in real if utc_day(r) == today)
    if daily_attempts_limit is not None and requests > daily_attempts_limit:
        breaches.append(
            f"provider requests on {today}: at least {requests}, over the limit of "
            f"{daily_attempts_limit}"
        )
    if monthly_cost_limit_usd is not None:
        month = [r for r in real if today.replace(day=1) <= utc_day(r) <= today and is_measured(r)]
        spent = sum(estimated_cost(r, prices[r.model]) for r in month if r.model in prices)
        if spent > monthly_cost_limit_usd:
            breaches.append(
                f"estimated cost of the month: at least USD {spent:.2f}, over the limit of "
                f"USD {monthly_cost_limit_usd:.2f}"
            )
        # A limit that silently ignores calls would look respected when it is not.
        blind = sum(r.model not in prices for r in month)
        if blind:
            breaches.append(
                f"the monthly cost limit cannot be checked: {blind} calls of this month use a "
                "model without a configured price"
            )
    return UsageReport(
        rows,
        breaches,
        notes,
        _budget(real, prices, today, daily_attempts_limit, monthly_cost_limit_usd),
    )


def _cost_is_unknown(record: UsageFigures, prices: Mapping[str, Price]) -> bool:
    """Whether something missing could change the cost: tokens of a free side cannot."""
    price = prices.get(record.model)
    if price is None:
        return True
    return (record.input_tokens is None and price.input_per_million > 0) or (
        record.output_tokens is None and price.output_per_million > 0
    )


def _budget(
    real: Sequence[UsageFigures],
    prices: Mapping[str, Price],
    today: date,
    daily_limit: int | None,
    monthly_limit: float | None,
) -> BudgetStatus:
    month_start = today.replace(day=1)
    day = [r for r in real if utc_day(r) == today]
    requests = sum(r.attempts or 1 for r in day)
    month = [r for r in real if month_start <= utc_day(r) <= today]
    priced = [r for r in month if r.model in prices and is_measured(r)]
    blind = any(_cost_is_unknown(r, prices) for r in month)
    # Nothing unknown and nothing priced means no cost; otherwise an unknown cost, not zero.
    cost = sum(estimated_cost(r, prices[r.model]) for r in priced) if priced or not blind else None

    uncounted = sum(r.attempts is None for r in day)
    # `within` only when what the limit needs is known; known consumption can already pass it.
    daily: BudgetState = "not_configured"
    if daily_limit is not None:
        if requests > daily_limit:
            daily = "passed"
        else:
            daily = "cannot_be_checked" if uncounted else "within"
    monthly: BudgetState = "not_configured"
    if monthly_limit is not None:
        if cost is not None and cost > monthly_limit:
            monthly = "passed"
        elif blind:
            monthly = "cannot_be_checked"
        else:
            monthly = "within"
    return BudgetStatus(
        day=today,
        requests_today=requests,
        requests_today_uncounted=uncounted,
        daily_requests_limit=daily_limit,
        daily_status=daily,
        month_start=month_start,
        month_cost_usd=cost,
        month_calls_without_cost=len(month) - len(priced),
        monthly_cost_limit_usd=monthly_limit,
        monthly_status=monthly,
    )
