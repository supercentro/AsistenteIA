from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.cases import golden_set_digest, load_golden_set
from tests.evaluation.judge.inputs import ScoringInput
from tests.evaluation.judge.preflight import GOLDEN_SET_DIGEST, check_provenance, preflight
from tests.evaluation.judge.references import References
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.judge_support import case, scoring_input

PLAN: dict[str, Any] = {"cases": ["a", "b"], "controls": {"a": "inventado"}}


def test_the_planned_requests_of_a_spike_and_of_a_full_run() -> None:
    data = scoring_input(case("a"), case("b"), case("c", reference=None))
    assert preflight(data, PLAN, 165) == 2 * 5 * 2 + 2
    assert preflight(data, None, 250) == 5 + 5 + 3


def test_a_spike_case_without_a_reference_is_refused() -> None:
    with pytest.raises(HarnessRefusedError, match="reference"):
        preflight(scoring_input(case("a"), case("b", reference=None)), PLAN, 165)


def test_a_full_run_without_any_reference_is_refused() -> None:
    with pytest.raises(HarnessRefusedError, match="reference"):
        preflight(scoring_input(case("a", reference=None)), None, 250)


@pytest.mark.parametrize(("plan", "cap"), [(PLAN, 201), (None, 251), (PLAN, 21)])
def test_a_cap_over_the_ceiling_or_under_the_plan_is_refused(
    plan: dict[str, Any] | None, cap: int
) -> None:
    with pytest.raises(HarnessRefusedError):
        preflight(scoring_input(case("a"), case("b")), plan, cap)


def test_a_spike_case_that_is_an_abstention_is_refused() -> None:
    abstention = case("b", answer="El material no contiene información sobre eso.")
    with pytest.raises(HarnessRefusedError, match="abstention"):
        preflight(scoring_input(case("a"), abstention), PLAN, 165)


FOLLOW: list[dict[str, str]] = [{"role": "user", "content": "Que es una clave?"}]


def test_a_follow_up_without_standalone_question_costs_less_and_cannot_be_in_the_spike() -> None:
    data = scoring_input(case("a"), case("b", history=FOLLOW))
    assert preflight(data, None, 250) == 5 + 4
    with pytest.raises(HarnessRefusedError, match="standalone"):
        preflight(data, PLAN, 165)


def refs() -> References:
    text = "Identifica de forma unica cada fila."
    return References("v1", {"a": ("approved", text)}, {"a": "¿Qué es A?"})


def approved_input(**more: Any) -> ScoringInput:
    values: dict[str, Any] = {
        "golden_set_digest": GOLDEN_SET_DIGEST,
        "reference_digest": refs().digest,
    }
    values.update(more)
    return scoring_input(case("a", history=FOLLOW, standalone="¿Qué es A?"), **values)


def test_the_committed_golden_set_and_approved_texts_are_accepted() -> None:
    check_provenance(approved_input(), refs())
    golden = load_golden_set(Path(__file__).resolve().parents[1] / "evaluation" / "golden_set")
    assert golden_set_digest(golden.root) == GOLDEN_SET_DIGEST


@pytest.mark.parametrize(
    "data",
    [
        approved_input(golden_set_digest="0" * 64),
        approved_input(reference_digest="0" * 64),
        replace(approved_input(), cases=[case("a", reference="otra")]),
        replace(approved_input(), cases=[case("a", standalone="otra")]),
    ],
)
def test_any_other_input_is_refused(data: ScoringInput) -> None:
    with pytest.raises(HarnessRefusedError):
        check_provenance(data, refs())


def test_a_resumed_run_plans_only_what_is_missing() -> None:
    data = scoring_input(case("a"), case("b"))
    done = {("pass-1", "a", "reference_coverage"), ("control", "a", "faithfulness")}
    assert preflight(data, PLAN, 165, done=done) == 2 * 5 * 2 + 2 - 2 - 2
    assert preflight(data, None, 250, done={("", "a", "faithfulness")}) == 10 - 2


def test_the_owner_raised_the_ceiling_of_the_spike_to_200() -> None:
    assert preflight(scoring_input(case("a"), case("b")), PLAN, 200) == 2 * 5 * 2 + 2
