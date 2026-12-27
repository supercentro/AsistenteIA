"""The bounded diagnostic of the two inputs that gave no score."""

import asyncio
import math
from typing import Any

import pytest

from tests.evaluation.judge.diagnostic import CAP, REPEATS, TARGETS, diagnose, reading
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase
from tests.evaluation.judge.scoring import FakeJudge
from tests.unit.judge_support import case


class Scripted(FakeJudge):
    def __init__(self, values: list[float]) -> None:
        super().__init__({})
        self.values = values
        self.asked: list[tuple[str, str]] = []

    async def score(self, metric: str, case: ScoringCase) -> float:
        value = await super().score(metric, case)
        self.asked.append((metric, case.case_id))
        return self.values.pop(0) if self.values else value


def run(values: list[float]) -> tuple[dict[str, Any], Scripted]:
    judge = Scripted(values)
    gate = RequestGate(CAP, retry_wait_seconds=0.0)
    judge.gate = gate
    cases = {(run, case_id): case(case_id) for run, case_id in TARGETS}
    return asyncio.run(diagnose(cases, judge, gate)), judge


def test_the_targets_and_the_bounds_are_fixed() -> None:
    assert TARGETS == ((2, "follow-02"), (1, "ans-hi04"))
    assert (REPEATS, CAP) == (3, 20)


def test_only_faithfulness_of_the_targets_is_asked_three_times_each() -> None:
    result, judge = run([])

    assert judge.asked == [("faithfulness", "follow-02")] * 3 + [("faithfulness", "ans-hi04")] * 3
    assert [t["reading"] for t in result["targets"]] == ["not reproduced"] * 2


def test_six_unusable_outputs_do_not_stop_it_and_none_is_asked_again() -> None:
    result, judge = run([math.nan] * 6)

    assert len(judge.asked) == 6
    assert [t["reading"] for t in result["targets"]] == ["reproducible"] * 2


@pytest.mark.parametrize(
    ("outcomes", "expected"),
    [
        (["unusable", "unusable", "scored"], "reproducible"),
        (["unusable", "scored", "scored"], "intermittent"),
        (["scored", "scored", "scored"], "not reproduced"),
        (["unusable", "unusable", "lost"], "reproducible"),
        (["unusable", "scored", "lost"], "incomplete"),
        (["scored", "scored", "not_sent"], "incomplete"),
    ],
)
def test_the_reading_was_fixed_before_running(outcomes: list[str], expected: str) -> None:
    assert reading(outcomes) == expected


def test_a_failure_before_any_request_is_not_an_unusable_output() -> None:
    class Broken(FakeJudge):
        async def score(self, metric: str, case: ScoringCase) -> float:
            raise TypeError("adapter")

    judge = Broken({})
    gate = RequestGate(CAP, retry_wait_seconds=0.0)
    judge.gate = gate
    cases = {(number, case_id): case(case_id) for number, case_id in TARGETS}

    result = asyncio.run(diagnose(cases, judge, gate))

    assert result["requests"] == 0
    assert [target["reading"] for target in result["targets"]] == ["incomplete"] * 2
