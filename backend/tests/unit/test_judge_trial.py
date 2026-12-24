"""The correctness trial and its gates E4 to E6."""

import asyncio
from typing import Any

import pytest

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase
from tests.evaluation.judge.trial import planned_requests, preflight_trial, render_trial, run_trial
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.correctness_support import CONTROLS, IDS, PLAN, Judge, thirty_two


def run(judge: Judge, cap: int = 200, labels: dict[str, str] | None = None) -> Any:
    judge.gate = RequestGate(cap)
    return asyncio.run(
        run_trial(
            thirty_two(),
            PLAN,
            judge,
            judge.gate,
            date="2026-12-23",
            revision="abc",
            labels=labels,
        )  # fmt: skip
    )


def passed(result: Any) -> list[bool | None]:
    return [result["gates"][gate]["passed"] for gate in ("E4", "E5", "E6")]


def test_a_judge_that_sees_the_errors_passes() -> None:
    result = run(Judge())
    assert passed(result) == [True, True, True]
    assert result["requests"] == 64 + 12 * 2
    assert result["controls_found"][IDS[0]] == {
        "built": "contradiction",
        "found": ["contradiction"],
    }


def test_the_worst_case_counts_every_possible_classification() -> None:
    assert planned_requests(thirty_two(), PLAN, done=()) == 144
    done = {("pass-1", IDS[0], "correctness"), ("pass-1", IDS[0], "error_types")}
    assert planned_requests(thirty_two(), PLAN, done=done) == 142


def test_a_blind_judge_fails_the_detection_gate() -> None:
    assert passed(run(Judge(blind=True))) == [True, True, False]


class Unstable(Judge):
    async def score(self, metric: str, case: ScoringCase) -> float:
        value = await super().score(metric, case)
        return 0.0 if self.label == "pass-2" else value


def test_passes_that_differ_fail_the_stability_gate() -> None:
    assert passed(run(Unstable()))[1] is False


class Silent(Judge):
    async def score(self, metric: str, case: ScoringCase) -> float:
        value = await super().score(metric, case)
        return 2.0 if case.case_id in IDS[20:23] else value


def test_three_unscored_cases_fail_the_coverage_gate() -> None:
    result = run(Silent())
    assert result["gates"]["E4"]["passed"] is False
    assert result["gates"]["E4"]["scored_in_both"] == 29


def test_a_run_stopped_by_the_cap_is_not_measured() -> None:
    result = run(Judge(), cap=20)
    assert passed(result) == [None, None, None]
    assert "cap of 20" in result["not_measured"]


def test_disagreements_with_the_labels_are_listed() -> None:
    labels = {key: "correct" for key in IDS[:28]} | {IDS[0]: "incorrect"}
    rows = run(Judge(), labels=labels)["disagreements"]
    assert [row["case_id"] for row in rows] == [IDS[0]]
    assert set(CONTROLS) <= set(IDS)


class Broken(Judge):
    """Every answer of the provider is unusable."""

    async def score(self, metric: str, case: ScoringCase) -> float:
        await super().score(metric, case)
        return 2.0


def test_a_run_closed_by_unusable_results_is_not_measured() -> None:
    result = run(Broken())
    assert passed(result) == [None, None, None]
    assert "without a usable result" in result["not_measured"]


class Denied(Judge):
    """The provider rejects every request of the second pass with a status no retry fixes."""

    async def score(self, metric: str, case: ScoringCase) -> float:
        assert self.gate is not None
        if self.label != "pass-2":
            return await super().score(metric, case)
        await self.gate.admit()
        self.gate.record(ok=False, transient=False)
        raise RuntimeError("403")


def test_a_rejected_request_is_asked_again_and_gates_are_not_measured() -> None:
    judge = Denied()
    result = run(judge)
    assert passed(result) == [None, None, None]
    assert judge.outcomes.count("lost") == 3 and "unusable" not in judge.outcomes


def test_a_difference_of_exactly_the_threshold_passes() -> None:
    class Edge(Judge):
        async def score(self, metric: str, case: ScoringCase) -> float:
            value = await super().score(metric, case)
            if case.case_id in IDS[:16] and value == 1.0:
                return 0.9 if self.label == "pass-1" else 0.6
            return value

    gate = run(Edge())["gates"]["E5"]
    assert gate["mean_absolute_difference"] == 0.15 and gate["passed"] is True


class LostControls(Judge):
    """The provider loses one control; the trial is not closed."""

    async def score(self, metric: str, case: ScoringCase) -> float:
        if self.label == "control" and case.case_id == IDS[0]:
            assert self.gate is not None
            await self.gate.admit()
            self.gate.record(ok=False)
            raise TimeoutError
        return await super().score(metric, case)


def test_a_lost_control_is_not_measured_rather_than_failed() -> None:
    result = run(LostControls())
    assert result["gates"]["E6"]["passed"] is None and result["gates"]["E4"]["passed"] is True


@pytest.mark.parametrize(
    ("controls", "cap", "why"),
    [
        ({IDS[30]: CONTROLS[IDS[0]]}, 200, "answered case"),
        ({"absent": CONTROLS[IDS[0]]}, 200, "answered case"),
        (CONTROLS, 100, "do not fit"),
    ],
)
def test_the_preflight_refuses_what_cannot_be_run(controls: Any, cap: int, why: str) -> None:
    with pytest.raises(HarnessRefusedError, match=why):
        preflight_trial(thirty_two(), {**PLAN, "controls": controls}, cap)


def test_a_resume_plans_no_classification_for_an_answer_already_correct() -> None:
    done = {(label, IDS[1], "correctness") for label in ("pass-1", "pass-2")}
    scores = {key: 1.0 for key in done}
    assert planned_requests(thirty_two(), PLAN, done=done, scores=scores) == 140


class Scattered(Judge):
    """Three answers are unusable in the second pass, never enough in a row to close the run."""

    async def score(self, metric: str, case: ScoringCase) -> float:
        value = await super().score(metric, case)
        return 2.0 if self.label == "pass-2" and case.case_id in IDS[12:30:6] else value


def test_a_resume_plans_no_classification_for_an_unusable_earlier_result() -> None:
    done = {(label, IDS[0], "correctness") for label in ("pass-1", "pass-2", "control")}
    scores: dict[tuple[str, str, str], float | None] = dict.fromkeys(done)
    assert planned_requests(thirty_two(), PLAN, done=done, scores=scores) == 144 - 6
    low = dict.fromkeys(done, 0.0)  # scored, not yet classified: the classification stays planned
    assert planned_requests(thirty_two(), PLAN, done=done, scores=low) == 144 - 3


def test_stability_with_too_few_pairs_is_not_measured() -> None:
    result = run(Scattered())
    assert result["gates"]["E4"]["passed"] is False
    assert result["gates"]["E5"]["passed"] is None


class UnusableControl(Judge):
    async def score(self, metric: str, case: ScoringCase) -> float:
        value = await super().score(metric, case)
        return 2.0 if self.label == "control" and case.case_id == IDS[0] else value


def test_an_unusable_control_is_not_reported_as_missed() -> None:
    result = run(UnusableControl())
    assert result["gates"]["E6"]["passed"] is None
    assert result["gates"]["E6"]["control_drop"][IDS[0]] is None


def test_the_report_states_where_the_labels_came_from() -> None:
    judge = Judge()
    judge.gate = RequestGate(200)
    body = asyncio.run(
        run_trial(
            thirty_two(),
            PLAN,
            judge,
            judge.gate,
            date="2026-12-23",
            revision="abc",
            labels={key: "correct" for key in IDS},
            origin="ai_assisted",
        )  # fmt: skip
    )
    assert body["labels_origin"] == "ai_assisted"
    body["endpoint"] = "stand-in"
    assert "not a human validation" in render_trial(body)
