"""Aggregates, filters and budget states of the usage dashboard (change `llm-usage-dashboard`)."""

from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import InvalidUsageRangeError
from app.core.llm_prices import parse_prices
from app.repositories.llm_usage_repository import UsageFigures
from app.services.llm_usage_dashboard import UsageDashboardService
from app.services.llm_usage_report import Price, build_report
from tests.integration.helpers import build_settings

TODAY = date(2026, 12, 10)
PRICES = {"m1": Price(input_per_million=2.0, output_per_million=4.0)}


def figures(days_ago: int = 0, **changes: Any) -> UsageFigures:
    values: dict[str, Any] = {
        "occurred_at": datetime(2026, 12, 10, 9, tzinfo=UTC) - timedelta(days=days_ago),
        "model": "m1",
        "backend": "gemini",
        "outcome": "success",
        "http_status": None,
        "attempts": 1,
        "latency_ms": 100,
        "input_tokens": 1_000_000,
        "output_tokens": 500_000,
        "reasoning_tokens": None,
        "cached_tokens": None,
    }
    return UsageFigures(**{**values, **changes})


class Records:
    def __init__(self, items: Sequence[UsageFigures]) -> None:
        self.items = list(items)
        self.reads: list[datetime] = []

    def list_figures(self, since: datetime) -> list[UsageFigures]:
        self.reads.append(since)
        return [item for item in self.items if item.occurred_at >= since]


def service(records: Records, **changes: Any) -> UsageDashboardService:
    options: dict[str, Any] = {
        "prices": PRICES,
        "retention_days": 90,
        "daily_attempts_limit": None,
        "monthly_cost_limit_usd": None,
        "recording": True,
        "today": lambda: TODAY,
    }
    return UsageDashboardService(records, **{**options, **changes})


def test_totals_days_and_rows() -> None:
    records = Records(
        [
            figures(attempts=3, latency_ms=300),
            figures(outcome="timeout", attempts=None, input_tokens=None, output_tokens=None),
            figures(1, outcome="blocked"),
        ]
    )

    result = service(records).get(None, None, None)

    totals = result.totals
    assert (totals.calls, totals.failures, totals.retries) == (3, 2, 2)
    assert (totals.errors.timeout, totals.errors.blocked, totals.errors.empty) == (1, 1, 0)
    assert (totals.calls_without_attempts, totals.calls_without_tokens) == (1, 1)
    assert (totals.input_tokens, totals.output_tokens) == (2_000_000, 1_000_000)
    assert totals.estimated_cost_usd == pytest.approx(8.0)
    assert totals.calls_without_cost == 1
    assert (totals.latency_avg_ms, totals.latency_max_ms) == (167, 300)
    assert [day.day for day in result.days] == [TODAY - timedelta(days=1), TODAY]
    assert [(row.day, row.model, row.calls) for row in result.rows] == [
        (TODAY - timedelta(days=1), "m1", 1),
        (TODAY, "m1", 2),
    ]
    assert (result.first_day, result.last_day) == (TODAY - timedelta(days=29), TODAY)


def test_rows_equal_those_of_the_command() -> None:
    items = [
        figures(attempts=2),
        figures(model="free"),
        figures(2, backend="fake", model="fake"),
        figures(2, input_tokens=None, output_tokens=None),
    ]

    result = service(Records(items)).get(None, None, None)
    command = build_report(items, PRICES, today=TODAY)

    for row, expected in zip(result.rows, command.rows, strict=True):
        assert (row.day, row.model, row.backend) == (expected.day, expected.model, expected.backend)
        assert (row.calls, row.failures) == (expected.calls, expected.failures)
        assert (row.input_tokens or 0, row.output_tokens or 0) == (
            expected.input_tokens,
            expected.output_tokens,
        )
        assert row.calls_without_tokens == expected.unmeasured_calls
        assert row.latency_avg_ms == expected.latency_avg_ms
        assert row.latency_max_ms == expected.latency_max_ms
        assert row.estimated_cost_usd == expected.estimated_cost_usd


def test_unknown_figures_are_not_zero() -> None:
    records = Records([figures(model="free", attempts=None, input_tokens=None, output_tokens=None)])

    totals = service(records).get(None, None, None).totals

    assert totals.calls == 1
    assert totals.retries is None
    assert totals.input_tokens is None and totals.output_tokens is None
    assert totals.estimated_cost_usd is None


def test_the_fake_model_is_listed_and_counted_apart() -> None:
    records = Records([figures(), figures(backend="fake", model="fake")])

    result = service(records).get(None, None, None)

    assert result.totals.calls == 1 and result.fake_model_calls == 1
    assert {row.backend for row in result.rows} == {"gemini", "fake"}
    fake = next(row for row in result.rows if row.backend == "fake")
    assert fake.estimated_cost_usd is None


def test_filters_by_range_and_model_but_not_the_model_list_or_the_budget() -> None:
    records = Records([figures(), figures(1, model="m2"), figures(40, model="old")])

    result = service(records, daily_attempts_limit=10).get(TODAY, TODAY, "m2")

    assert result.rows == [] and result.totals.calls == 0
    assert result.models == ["m1", "m2", "old"]
    assert result.budget.requests_today == 1


def test_no_records() -> None:
    result = service(Records([])).get(None, None, None)

    assert result.rows == [] and result.days == [] and result.models == []
    assert result.totals.estimated_cost_usd is None and result.totals.latency_avg_ms is None
    assert result.budget.month_cost_usd == 0


@pytest.mark.parametrize(
    ("first", "last"),
    [
        (TODAY, TODAY - timedelta(days=1)),
        (TODAY - timedelta(days=90), TODAY),
        (TODAY, TODAY + timedelta(days=1)),
        (None, TODAY - timedelta(days=90)),
        (date.min, None),
        (None, date.max),
        (None, date.min),
    ],
)
def test_an_invalid_range_is_refused_before_reading(first: date | None, last: date | None) -> None:
    records = Records([])

    with pytest.raises(InvalidUsageRangeError):
        service(records).get(first, last, None)

    assert records.reads == []


def test_the_whole_retention_is_accepted_and_a_short_retention_shortens_the_default() -> None:
    result = service(Records([])).get(TODAY - timedelta(days=89), TODAY, None)
    assert result.first_day == TODAY - timedelta(days=89)

    short = service(Records([]), retention_days=7).get(None, None, None)
    assert short.first_day == TODAY - timedelta(days=6)


@pytest.mark.parametrize(
    ("limits", "items", "daily", "monthly"),
    [
        ({}, [figures()], "not_configured", "not_configured"),
        ({"daily_attempts_limit": 2, "monthly_cost_limit_usd": 10.0}, [], "within", "within"),
        (
            {"daily_attempts_limit": 1, "monthly_cost_limit_usd": 1.0},
            [figures(attempts=2)],
            "passed",
            "passed",
        ),
        (
            {"monthly_cost_limit_usd": 100.0},
            [figures(model="free")],
            "not_configured",
            "cannot_be_checked",
        ),
        (
            {"monthly_cost_limit_usd": 100.0},
            [figures(model="free", input_tokens=None, output_tokens=None)],
            "not_configured",
            "cannot_be_checked",
        ),
        (
            {"monthly_cost_limit_usd": 100.0},
            [figures(input_tokens=None, output_tokens=None)],
            "not_configured",
            "cannot_be_checked",
        ),
        (
            {"monthly_cost_limit_usd": 1.0},
            [figures(), figures(model="free")],
            "not_configured",
            "passed",
        ),
    ],
)
def test_budget_states(
    limits: dict[str, Any], items: list[UsageFigures], daily: str, monthly: str
) -> None:
    budget = service(Records(items), **limits).get(None, None, None).budget

    assert (budget.daily_status, budget.monthly_status) == (daily, monthly)


@pytest.mark.parametrize(
    ("items", "daily", "monthly"),
    [
        # Every figure is known.
        ([figures()], "within", "within"),
        # One unknown figure is enough not to say that a limit is respected.
        ([figures(), figures(attempts=None)], "cannot_be_checked", "within"),
        (
            [figures(), figures(input_tokens=None, output_tokens=None)],
            "within",
            "cannot_be_checked",
        ),
        ([figures(output_tokens=None)], "within", "cannot_be_checked"),
        ([figures(input_tokens=None)], "within", "cannot_be_checked"),
        # Known consumption over the limit is passed whatever else is unknown.
        ([figures(attempts=9), figures(attempts=None)], "passed", "within"),
        ([figures(input_tokens=9_000_000, output_tokens=None)], "within", "passed"),
        # Yesterday's unknown count does not affect today; the month still includes yesterday.
        ([figures(1, attempts=None, output_tokens=None)], "within", "cannot_be_checked"),
        # Calls of the fake model consume nothing.
        ([figures(backend="fake", attempts=None, output_tokens=None)], "within", "within"),
    ],
)
def test_a_limit_is_said_respected_only_when_every_figure_is_known(
    items: list[UsageFigures], daily: str, monthly: str
) -> None:
    result = service(Records(items), daily_attempts_limit=5, monthly_cost_limit_usd=10.0).get(
        None, None, None
    )

    assert (result.budget.daily_status, result.budget.monthly_status) == (daily, monthly)


@pytest.mark.parametrize(
    ("prices", "changes", "monthly", "cost"),
    [
        # Unknown tokens of a side that costs nothing cannot change the cost.
        ((0, 0), {"input_tokens": None, "output_tokens": None}, "within", 0.0),
        ((2, 0), {"output_tokens": None}, "within", 2.0),
        ((0, 4), {"input_tokens": None}, "within", 2.0),
        # The unknown side has a price.
        ((2, 0), {"input_tokens": None}, "cannot_be_checked", 0.0),
        ((2, 4), {"input_tokens": None, "output_tokens": None}, "cannot_be_checked", None),
    ],
)
def test_unknown_tokens_block_the_monthly_check_only_when_they_have_a_price(
    prices: tuple[float, float], changes: dict[str, Any], monthly: str, cost: float | None
) -> None:
    price_list = parse_prices(
        f'{{"m1": {{"input_per_million": {prices[0]}, "output_per_million": {prices[1]}}}}}'
    )
    result = service(
        Records([figures(**changes)]), prices=price_list, monthly_cost_limit_usd=10.0
    ).get(None, None, None)

    assert (result.budget.monthly_status, result.budget.month_cost_usd) == (monthly, cost)


@pytest.mark.parametrize(
    ("items", "daily", "monthly"),
    [
        ([], "cannot_be_checked", "cannot_be_checked"),
        ([figures()], "cannot_be_checked", "cannot_be_checked"),
        ([figures(attempts=9, input_tokens=9_000_000)], "passed", "passed"),
    ],
)
def test_with_metering_off_no_limit_is_said_to_be_respected(
    items: list[UsageFigures], daily: str, monthly: str
) -> None:
    result = service(
        Records(items), recording=False, daily_attempts_limit=5, monthly_cost_limit_usd=10.0
    ).get(None, None, None)

    assert result.recording is False
    assert (result.budget.daily_status, result.budget.monthly_status) == (daily, monthly)
    if not items:
        assert result.budget.month_cost_usd is None


def test_no_response_field_can_identify_a_record() -> None:
    result = service(Records([figures()])).get(None, None, None)

    text = result.model_dump_json()
    for forbidden in ('"id"', "occurred_at", "http_status", "user", "subject", "conversation"):
        assert forbidden not in text


def settings(**changes: Any) -> Settings:
    return build_settings("postgresql+psycopg://user:pw@localhost:5432/contract_test", **changes)


def test_the_dashboard_is_off_by_default_and_then_ignores_a_bad_price_list() -> None:
    assert settings().llm_usage_dashboard_enabled is False
    assert settings(llm_usage_prices="not json").llm_usage_prices == "not json"


def test_with_the_dashboard_on_a_bad_price_list_or_limit_stops_the_start() -> None:
    with pytest.raises(ValidationError, match="LLM_USAGE_PRICES"):
        settings(llm_usage_dashboard_enabled=True, llm_usage_prices="not json")
    with pytest.raises(ValidationError):
        settings(llm_usage_monthly_cost_limit_usd=float("inf"))
