"""Totals, estimated cost and budget thresholds (change `llm-usage-metering`). Pure functions.

Cost is an estimate from configured prices, not a bill: calls without token figures are not
priced, cached tokens are priced as ordinary input, and the provider's console is the authority.
"""

import json
import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date

from app.repositories.llm_usage_repository import UsageRecord

_PRICE_ERROR = (
    'LLM_USAGE_PRICES must be JSON: {"model": {"input_per_million": 0.1, '
    '"output_per_million": 0.4}} with numbers of zero or more'
)


@dataclass(frozen=True)
class Price:
    input_per_million: float
    output_per_million: float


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


@dataclass(frozen=True)
class UsageReport:
    rows: list[UsageRow]
    breaches: list[str]
    notes: list[str]


def parse_prices(raw: str | None) -> dict[str, Price]:
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        prices = {}
        for model, entry in data.items():
            values = (entry["input_per_million"], entry["output_per_million"])
            if any(
                isinstance(v, bool)
                or not isinstance(v, int | float)
                or v < 0
                or not math.isfinite(v)
                for v in values
            ):
                raise ValueError(_PRICE_ERROR)
            prices[str(model)] = Price(float(values[0]), float(values[1]))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        raise ValueError(_PRICE_ERROR) from None
    return prices


def _measured(record: UsageRecord) -> bool:
    return record.input_tokens is not None or record.output_tokens is not None


def _cost(record: UsageRecord, price: Price) -> float:
    return (
        (record.input_tokens or 0) * price.input_per_million
        + (record.output_tokens or 0) * price.output_per_million
    ) / 1_000_000


def _day(record: UsageRecord) -> date:
    return record.occurred_at.astimezone(UTC).date()


def build_report(
    records: Sequence[UsageRecord],
    prices: Mapping[str, Price],
    *,
    today: date,
    daily_attempts_limit: int | None = None,
    monthly_cost_limit_usd: float | None = None,
) -> UsageReport:
    groups: dict[tuple[date, str, str], list[UsageRecord]] = defaultdict(list)
    for record in records:
        groups[(_day(record), record.model, record.backend)].append(record)
    rows = []
    for (day, model, backend), items in sorted(groups.items()):
        # The fake model reaches no provider: its rows are shown, never priced or counted.
        price = prices.get(model) if backend == "gemini" else None
        measured = [item for item in items if _measured(item)]
        cost = sum(_cost(item, price) for item in measured) if price and measured else None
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
            )
        )
    real = [r for r in records if r.backend == "gemini"]
    unpriced = sorted({r.model for r in real if r.model not in prices})
    notes = [f"no price configured for model {name}: its cost is unknown" for name in unpriced]
    breaches = []
    # A call whose requests were not counted made at least one. The day is the UTC day.
    requests = sum(r.attempts or 1 for r in real if _day(r) == today)
    if daily_attempts_limit is not None and requests > daily_attempts_limit:
        breaches.append(
            f"provider requests on {today}: at least {requests}, over the limit of "
            f"{daily_attempts_limit}"
        )
    if monthly_cost_limit_usd is not None:
        month = [r for r in real if today.replace(day=1) <= _day(r) <= today and _measured(r)]
        spent = sum(_cost(r, prices[r.model]) for r in month if r.model in prices)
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
    return UsageReport(rows, breaches, notes)
