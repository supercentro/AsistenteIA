"""Latency and token figures of a run. They vary between runs and are never a quality metric."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

FIGURES = ("retrieval_ms", "generation_ms", "input_tokens", "output_tokens", "reasoning_tokens")


@dataclass(frozen=True)
class CaseTiming:
    case_id: str
    retrieval_ms: float | None = None
    generation_ms: float | None = None  # only calls that answered
    input_tokens: int | None = None  # None: the provider did not say
    output_tokens: int | None = None
    reasoning_tokens: int | None = None


@dataclass(frozen=True)
class Summary:
    n: int
    p50: float | None
    p95: float | None
    max: float | None


@dataclass(frozen=True)
class Performance:
    cases: list[CaseTiming]
    aggregates: dict[str, Summary]


def summarize(values: Sequence[float | None]) -> Summary:
    """Nearest-rank percentiles of the known values."""
    known = sorted(value for value in values if value is not None)
    if not known:
        return Summary(0, None, None, None)

    def rank(share: float) -> float:
        return known[math.ceil(share * len(known)) - 1]

    return Summary(len(known), rank(0.50), rank(0.95), known[-1])


def performance(cases: Sequence[CaseTiming]) -> Performance:
    return Performance(
        list(cases),
        {name: summarize([getattr(case, name) for case in cases]) for name in FIGURES},
    )
