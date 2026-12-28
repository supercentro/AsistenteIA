"""Replays the inputs of the two metrics that gave no score (change `rag-evaluation-pipeline`).

It looks for the cause, not for a rate. It is not a measurement run: no result file, no record
and no score of it is used anywhere.
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from tests.evaluation.judge.answers import strip_citation_markers, strip_source_footer
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase
from tests.evaluation.judge.scoring import RAGAS, Judge, _one

# (pilot run, case): faithfulness gave no score there. Fixed before running.
TARGETS = ((2, "follow-02"), (1, "ans-hi04"))
METRIC = "faithfulness"
REPEATS = 3
PLANNED = len(TARGETS) * REPEATS * 2  # faithfulness is two requests
CAP = 20  # passing retries included


def reading(outcomes: Sequence[str]) -> str:
    """Fixed before running. Not reproduced does not mean solved."""
    unusable = list(outcomes).count("unusable")
    if unusable >= 2:
        return "reproducible"
    if any(item in ("lost", "not_sent") for item in outcomes):
        return "incomplete"
    return "intermittent" if unusable else "not reproduced"


def as_sent(case: ScoringCase, metric: str = METRIC) -> ScoringCase:
    """The case as the scorer sends it to a metric."""
    sent = replace(case, answer=strip_source_footer(case.answer))
    if metric in RAGAS.without_markers:
        sent = replace(sent, answer=strip_citation_markers(sent.answer, len(sent.blocks)))
    return sent


async def attempt(
    sent: ScoringCase, judge: Judge, gate: RequestGate, metric: str = METRIC
) -> dict[str, Any]:
    """One asking of the metric and how it ended."""
    failed, before = gate.provider_failures, gate.requests
    value, reason, unusable = await _one(judge, gate, metric, sent, RAGAS)
    if gate.requests == before:
        outcome = "not_sent"  # nothing was asked, so nothing was answered
    elif unusable:
        outcome = "unusable"
    elif value is not None:
        outcome = "scored"
    else:
        outcome = "lost" if gate.provider_failures > failed else "not_sent"
    return {
        "outcome": outcome,
        "score": value,
        "reason": reason,
        "requests": gate.requests - before,
    }


async def diagnose(
    cases: Mapping[tuple[int, str], ScoringCase], judge: Judge, gate: RequestGate
) -> dict[str, Any]:
    targets: list[dict[str, Any]] = []
    for run, case_id in TARGETS:
        case = cases[(run, case_id)]
        sent = as_sent(case)
        attempts: list[dict[str, Any]] = []
        for number in range(1, REPEATS + 1):
            judge.label = f"run-{run}/{number}"
            attempts.append(await attempt(sent, judge, gate))
        targets.append(
            {
                "run": run,
                "case_id": case_id,
                "metric": METRIC,
                "attempts": attempts,
                "reading": reading([item["outcome"] for item in attempts]),
            }
        )
    return {"requests": gate.requests, "targets": targets}
