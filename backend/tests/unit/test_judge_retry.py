"""One more attempt for a score the judge did not give, and never for a score it gave."""

import asyncio
import math
from pathlib import Path
from typing import Any

from tests.evaluation.judge.correctness import CORRECTNESS
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput
from tests.evaluation.judge.report import to_dict
from tests.evaluation.judge.results import convert
from tests.evaluation.judge.resume import load_earlier, retried_of, scores_of
from tests.evaluation.judge.scoring import (
    SCORING_SETTINGS,
    FakeJudge,
    ScoringReport,
    run_scoring,
)
from tests.unit.judge_support import case, scoring_input

PARTIAL = "El material no contiene ese dato, pero explica otra cosa [1]."


class Unsteady(FakeJudge):
    """Gives no score the first `times` times a metric of a case is asked."""

    def __init__(self, times: int, metric: str = "faithfulness", value: float = 0.0) -> None:
        super().__init__({metric: value})
        self.times, self.metric = times, metric
        self.asked: list[str] = []

    async def score(self, metric: str, case: ScoringCase) -> float:
        self.asked.append(metric)
        value = await super().score(metric, case)
        if metric == self.metric and self.times:
            self.times -= 1
            return math.nan
        return value


def score(
    data: ScoringInput, judge: FakeJudge, *, cap: int = 100, planned: int = 5
) -> ScoringReport:
    """`planned` is what preflight would say: 5 requests for a case (2 + 1 + 2)."""
    gate = RequestGate(cap, retry_wait_seconds=0.0)
    judge.gate = gate
    return asyncio.run(
        run_scoring(data, judge, gate, date="2026-12-26", revision="abc", planned_requests=planned)
    )


def test_an_unusable_score_is_asked_once_more_and_recorded() -> None:
    judge = Unsteady(1, value=0.0)

    report = score(scoring_input(case("a1")), judge)

    assert report.cases[0].scores["faithfulness"] == 0.0
    assert report.cases[0].retried == ["faithfulness"] and report.requests == 4
    assert judge.outcomes[:2] == ["unusable", "scored"]


def test_twice_unusable_stays_missing() -> None:
    judge = Unsteady(5)

    report = score(scoring_input(case("a1")), judge)

    assert report.cases[0].scores["faithfulness"] is None
    assert judge.asked.count("faithfulness") == 2
    assert report.cases[0].retried == ["faithfulness"]


def test_a_score_of_zero_is_not_asked_again() -> None:
    judge = Unsteady(0, value=0.0)

    report = score(scoring_input(case("a1")), judge)

    assert judge.asked.count("faithfulness") == 1 and report.cases[0].retried == []


def test_without_margin_there_is_no_second_attempt() -> None:
    # 1 sent, faithfulness may cost 2 more, 3 still planned: 6 are needed
    for cap, asked in ((5, 1), (6, 2)):
        judge = Unsteady(1)
        score(scoring_input(case("a1")), judge, cap=cap)
        assert judge.asked.count("faithfulness") == asked


class Retrying(Unsteady):
    """The first case also loses one request to a passing provider error."""

    async def score(self, metric: str, case: ScoringCase) -> float:
        if case.case_id == "a1" and metric == "answer_relevancy":
            assert self.gate is not None
            await self.gate.admit()
        return await super().score(metric, case)


def test_a_second_attempt_never_takes_a_request_another_case_needs() -> None:
    data = scoring_input(case("a1"), case("a2"), case("a3"))

    report = score(data, Retrying(2, metric="faithfulness"), cap=16, planned=15)

    assert all(value is not None for value in report.cases[2].scores.values())


def test_a_failed_request_is_not_an_unusable_score() -> None:
    judge = FakeJudge(fail={("a1", "faithfulness"): OSError()})

    report = score(scoring_input(case("a1")), judge)

    assert report.cases[0].retried == [] and report.requests == 3


def test_a_resume_keeps_the_score_of_the_second_attempt_and_asks_nothing() -> None:
    entries: list[dict[str, Any]] = [
        {"run": "", "case_id": "a1", "metric": "faithfulness", "outcome": "unusable"},
        {"run": "", "case_id": "a1", "metric": "faithfulness", "outcome": "scored", "score": 1},
    ]

    assert scores_of(entries) == {("", "a1", "faithfulness"): 1.0}
    assert retried_of(entries) == {("", "a1", "faithfulness")}


def test_the_class_and_the_retries_reach_the_result_file(tmp_path: Path) -> None:
    judge = Unsteady(1)
    report = score(scoring_input(case("a1"), case("a2", answer=PARTIAL)), judge)
    body = to_dict(report)
    body.update(requests=report.requests, endpoint="provider")
    body["header"].update(tool="ragas")
    import json

    found = convert(json.dumps(body).encode("utf-8"))["cases"]

    assert found[0]["retried_metrics"] == ["ragas.faithfulness"]
    assert "partial_refusal" not in found[0] and found[0]["abstention"] is False
    assert found[1]["partial_refusal"] is True and found[1]["abstention"] is False
    assert report.aggregates["faithfulness"]["total"] == 2  # a partial refusal is in the means


def test_both_engines_record_the_rules_so_neither_keeps_the_old_series() -> None:
    for settings in (SCORING_SETTINGS, CORRECTNESS.settings):
        assert (settings["abstention_rule"], settings["unusable_retries"]) == ("refusal-2", 1)


def test_a_resume_that_sends_nothing_still_gives_a_result() -> None:
    import json

    report = score(scoring_input(case("a1")), FakeJudge())
    body = to_dict(report)
    body.update(requests=0, judge_tokens={}, endpoint="provider")
    body["header"].update(tool="ragas")

    assert convert(json.dumps(body).encode("utf-8"))["judge_tokens"] == {"input": 0, "output": 0}


def test_unknown_tokens_of_requests_made_are_not_invented() -> None:
    import json

    report = score(scoring_input(case("a1")), FakeJudge())
    body = to_dict(report)
    body.update(requests=3, judge_tokens={}, endpoint="provider")
    body["header"].update(tool="ragas")

    assert convert(json.dumps(body).encode("utf-8"))["judge_tokens"] == {}


def test_a_retry_whose_request_was_lost_is_still_recorded(tmp_path: Path) -> None:
    import json

    entry = {"run": "", "case_id": "a1", "metric": "faithfulness"}
    (tmp_path / "run.json").write_text("{}", encoding="utf-8")
    (tmp_path / "trace.json").write_text(
        json.dumps([{**entry, "outcome": "unusable"}, {**entry, "outcome": "lost"}]),
        encoding="utf-8",
    )

    assert retried_of(load_earlier(tmp_path, {})) == {("", "a1", "faithfulness")}
