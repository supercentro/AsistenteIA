"""Totals, estimated cost and thresholds of the usage report (change `llm-usage-metering`)."""

import uuid
from datetime import UTC, date, datetime

import pytest

from app.services.llm_usage import UsageRecord
from app.services.llm_usage_report import Price, build_report, parse_prices

DAY = datetime(2026, 12, 10, 9, tzinfo=UTC)


def record(**changes: object) -> UsageRecord:
    values: dict[str, object] = {
        "id": uuid.uuid4(),
        "occurred_at": DAY,
        "model": "m1",
        "backend": "gemini",
        "outcome": "success",
        "http_status": None,
        "attempts": 1,
        "latency_ms": 100,
        "input_tokens": 1_000_000,
        "output_tokens": 500_000,
        "reasoning_tokens": 0,
        "cached_tokens": 0,
    }
    return UsageRecord(**{**values, **changes})  # type: ignore[arg-type]


PRICES = {"m1": Price(input_per_million=2.0, output_per_million=4.0)}


def report(records: list[UsageRecord], **limits: object) -> "object":
    return build_report(records, PRICES, today=date(2026, 12, 10), **limits)  # type: ignore[arg-type]


def test_totals_and_cost_per_day_and_model() -> None:
    result = build_report(
        [
            record(attempts=3, latency_ms=300),
            record(outcome="provider_error", input_tokens=None, output_tokens=None, attempts=None),
        ],
        PRICES,
        today=date(2026, 12, 10),
    )

    (row,) = result.rows
    assert (row.day, row.model, row.calls, row.failures) == (date(2026, 12, 10), "m1", 2, 1)
    assert (row.attempts, row.calls_without_attempts) == (3, 1)
    assert (row.input_tokens, row.output_tokens, row.unmeasured_calls) == (1_000_000, 500_000, 1)
    assert row.latency_max_ms == 300 and row.latency_avg_ms == 200
    assert row.estimated_cost_usd == pytest.approx(4.0)


def test_a_model_without_a_price_costs_unknown_not_zero() -> None:
    result = build_report([record(model="sin-precio")], PRICES, today=date(2026, 12, 10))

    assert result.rows[0].estimated_cost_usd is None
    assert any("no price" in note for note in result.notes)


def test_a_day_over_the_attempt_limit_is_reported() -> None:
    result = build_report(
        [record(attempts=6), record(attempts=None)],
        PRICES,
        today=date(2026, 12, 10),
        daily_attempts_limit=6,
    )

    assert len(result.breaches) == 1 and "at least 7" in result.breaches[0]


def test_the_month_over_the_cost_limit_is_reported() -> None:
    result = build_report(
        [record(), record(occurred_at=datetime(2026, 11, 30, tzinfo=UTC))],
        PRICES,
        today=date(2026, 12, 10),
        monthly_cost_limit_usd=3.0,
    )

    assert len(result.breaches) == 1 and "4.00" in result.breaches[0]


def test_within_the_limits_nothing_is_reported() -> None:
    result = build_report(
        [record()],
        PRICES,
        today=date(2026, 12, 10),
        daily_attempts_limit=10,
        monthly_cost_limit_usd=100.0,
    )

    assert result.breaches == []


def test_prices_are_read_from_a_json_setting() -> None:
    prices = parse_prices('{"m1": {"input_per_million": 0.1, "output_per_million": 0.4}}')

    assert prices == {"m1": Price(0.1, 0.4)}
    assert parse_prices(None) == {} and parse_prices("") == {}


@pytest.mark.parametrize(
    "raw",
    [
        "[]",
        "{",
        '{"m": {}}',
        '{"m": {"input_per_million": -1, "output_per_million": 1}}',
        '{"m": {"input_per_million": NaN, "output_per_million": 1}}',
        '{"m": {"input_per_million": 1, "output_per_million": Infinity}}',
        '{"m": {"input_per_million": 1%s, "output_per_million": 1}}' % ("0" * 400),
    ],
)
def test_a_wrong_price_setting_is_refused(raw: str) -> None:
    with pytest.raises(ValueError, match="LLM_USAGE_PRICES"):
        parse_prices(raw)


def test_records_of_the_fake_model_are_neither_priced_nor_counted_as_provider_requests() -> None:
    result = build_report(
        [record(backend="fake", attempts=50)],
        PRICES,
        today=date(2026, 12, 10),
        daily_attempts_limit=1,
        monthly_cost_limit_usd=0.5,
    )

    (row,) = result.rows
    assert row.backend == "fake" and row.estimated_cost_usd is None
    assert result.breaches == [] and result.notes == []


def test_a_cost_limit_that_cannot_be_checked_is_reported() -> None:
    result = build_report(
        [record(model="otro-nombre-001")],
        PRICES,
        today=date(2026, 12, 10),
        monthly_cost_limit_usd=100.0,
    )

    assert len(result.breaches) == 1 and "cannot be checked" in result.breaches[0]


def test_calls_without_tokens_and_free_models_raise_no_false_alarm() -> None:
    free = {"m1": Price(0.0, 0.0)}
    result = build_report(
        [record(), record(model="otro", input_tokens=None, output_tokens=None)],
        free,
        today=date(2026, 12, 10),
        monthly_cost_limit_usd=0.01,
    )

    assert result.breaches == []
