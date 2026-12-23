import asyncio
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase
from tests.evaluation.judge.scoring import METRICS, FakeJudge
from tests.evaluation.judge.spike import load_plan, run_spike
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.judge_support import case, scoring_input

IDS = [f"c{n}" for n in range(10)]
PLAN: dict[str, Any] = {"cases": IDS, "controls": {key: "inventado" for key in IDS[:4]}}


class Judge(FakeJudge):
    """Scores a control low unless told to be blind."""

    def __init__(self, blind: bool = False) -> None:
        super().__init__()
        self.blind = blind

    async def score(self, metric: str, case: ScoringCase) -> float:
        value = await super().score(metric, case)
        return 0.0 if case.answer == "inventado" and not self.blind else value


def run(judge: FakeJudge, cap: int = 200) -> Any:
    gate = RequestGate(cap)
    judge.gate = gate
    data = scoring_input(*[case(key) for key in IDS])
    return asyncio.run(run_spike(data, PLAN, judge, gate, date="2026-12-21", revision="abc"))


def test_two_passes_and_the_controls_pass_the_quality_gates() -> None:
    result = run(Judge())
    assert result["requests"] == 10 * 3 * 2 + 4
    assert result["gates"]["G4"]["passed"] and result["gates"]["G5"]["passed"]
    assert result["gates"]["G6"]["passed"]


def test_a_judge_that_does_not_see_the_invention_fails_g6() -> None:
    assert not run(Judge(blind=True))["gates"]["G6"]["passed"]


def test_a_run_stopped_by_the_cap_is_not_measured_rather_than_failed() -> None:
    result = run(Judge(), cap=20)
    assert [result["gates"][g]["passed"] for g in ("G4", "G5", "G6")] == [None, None, None]
    assert "cap of 20" in result["not_measured"]


def test_the_published_plan_is_complete() -> None:
    plan = load_plan(Path(__file__).resolve().parents[1] / "evaluation" / "spike_v0_2.json")
    assert len(plan["cases"]) == 10 and len(plan["controls"]) == 4
    assert set(plan["controls"]) <= set(plan["cases"])


def test_a_plan_naming_a_case_that_is_not_in_the_input_is_refused() -> None:
    gate = RequestGate(10)
    judge = FakeJudge()
    judge.gate = gate
    with pytest.raises(HarnessRefusedError):
        asyncio.run(run_spike(scoring_input(case("zz")), PLAN, judge, gate, date="d", revision="r"))


@pytest.mark.parametrize(("control", "passed"), [(0.85, False), (0.84, True)])
def test_g6_asks_for_a_drop_greater_than_the_tolerated_instability(
    control: float, passed: bool
) -> None:
    class Slight(FakeJudge):
        async def score(self, metric: str, case: ScoringCase) -> float:
            value = await super().score(metric, case)
            return control if case.answer == "inventado" else value

    assert run(Slight())["gates"]["G6"]["passed"] is passed


def test_each_pass_and_the_controls_are_labelled_for_the_trace() -> None:
    labels: list[str] = []

    class Spy(FakeJudge):
        async def score(self, metric: str, case: ScoringCase) -> float:
            labels.append(self.label)
            return await super().score(metric, case)

    run(Spy())
    assert [labels.count(name) for name in ("pass-1", "pass-2", "control")] == [30, 30, 4]


class Losing(FakeJudge):
    """Loses the given scores of the first pass; `outage` says whether the provider did it."""

    def __init__(self, cases: int, outage: bool) -> None:
        super().__init__()
        self.lost = {f"c{9 - n}" for n in range(cases)}
        self.outage = outage

    async def score(self, metric: str, case: ScoringCase) -> float:
        failing = self.label == "pass-1" and metric == "answer_relevancy"
        if failing and case.case_id in self.lost:
            if not self.outage:
                raise ValueError("unusable")
            assert self.gate is not None
            await self.gate.admit()
            self.gate.record(ok=False)
            raise OSError
        value = await super().score(metric, case)
        return 0.0 if case.answer == "inventado" else value


@pytest.mark.parametrize(("outage", "passed"), [(True, None), (False, False)])
def test_a_gate_missed_only_through_provider_losses_is_not_measured(
    outage: bool, passed: bool | None
) -> None:
    result = run(Losing(2, outage))
    assert result["gates"]["G4"]["passed"] is passed
    assert result["gates"]["G5"]["passed"] is passed
    assert result["gates"]["G6"]["passed"] is True


def test_provider_losses_do_not_hide_a_gate_the_scores_already_fail() -> None:
    class Blind(Losing):
        async def score(self, metric: str, case: ScoringCase) -> float:
            value = await super().score(metric, case)
            return 1.0 if case.answer == "inventado" else value

    assert run(Blind(2, True))["gates"]["G6"]["passed"] is False


def test_a_resumed_trial_requests_only_what_is_missing() -> None:
    earlier = {("pass-1", key, m): 1.0 for key in IDS for m in METRICS}
    gate = RequestGate(200)
    judge = Judge()
    judge.gate = gate
    data = scoring_input(*[case(key) for key in IDS])
    result = asyncio.run(
        run_spike(data, PLAN, judge, gate, date="d", revision="r", earlier=earlier)
    )
    assert result["requests"] == 10 * 3 + 4
    assert result["gates"]["G5"]["passed"]


class Scripted(FakeJudge):
    """Each (run, case, metric) may be `lost`, `unusable` or a value; the rest scores 1."""

    def __init__(self, script: dict[tuple[str, str, str], float | str]) -> None:
        super().__init__()
        self.script = script

    async def score(self, metric: str, case: ScoringCase) -> float:
        what = self.script.get((self.label, case.case_id, metric))
        if what == "lost":
            assert self.gate is not None
            await self.gate.admit()
            self.gate.record(ok=False)
            raise OSError
        value = await super().score(metric, case)
        if what == "unusable":
            return 2.0
        if isinstance(what, float):
            return what
        return 0.0 if case.answer == "inventado" else value


@pytest.mark.parametrize(("second", "passed"), [(0.8, False), (0.82, None)])
def test_g5_with_too_few_pairs_fails_if_no_lost_pair_could_save_it(
    second: float, passed: bool | None
) -> None:
    # 8 pairs; the two lost ones at best add a gap of 0 each: 8 x 0.20 / 10 = 0.16.
    script: dict[tuple[str, str, str], float | str] = {
        ("pass-2", key, "answer_relevancy"): second for key in IDS
    }
    script |= {("pass-1", key, "answer_relevancy"): "lost" for key in IDS[8:]}
    assert run(Scripted(script))["gates"]["G5"]["passed"] is passed


@pytest.mark.parametrize(
    ("original", "control", "passed"),
    [
        ("lost", 1.0, False),  # nothing can drop 0.15 above a control that scored 1
        ("lost", 0.85, False),
        ("lost", 0.84, None),
        (0.1, "lost", False),  # nor can a control fall more than the original scored
        (0.5, "lost", None),
        ("unusable", "lost", False),
        ("lost", "unusable", False),
    ],
)
def test_g6_is_not_measured_only_if_the_lost_score_could_still_pass_it(
    original: float | str, control: float | str, passed: bool | None
) -> None:
    script: dict[tuple[str, str, str], float | str] = {
        ("pass-1", "c0", "faithfulness"): original,
        ("control", "c0", "faithfulness"): control,
    }
    assert run(Scripted(script))["gates"]["G6"]["passed"] is passed


@pytest.mark.parametrize(("second", "passed"), [(0.84, None), (0.8, False)])
def test_g5_with_enough_pairs_is_not_failed_while_a_lost_pair_could_still_pass_it(
    second: float, passed: bool | None
) -> None:
    # 9 pairs and 1 lost: 9 x 0.16 / 10 = 0.144 could pass, 9 x 0.20 / 10 = 0.18 could not.
    script: dict[tuple[str, str, str], float | str] = {
        ("pass-2", key, "answer_relevancy"): second for key in IDS
    }
    script[("pass-1", "c9", "answer_relevancy")] = "lost"
    assert run(Scripted(script))["gates"]["G5"]["passed"] is passed
