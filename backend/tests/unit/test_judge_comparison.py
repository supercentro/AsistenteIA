import copy
from typing import Any

import pytest

from tests.evaluation.judge.comparison import compare

BASE: dict[str, Any] = {
    "header": {
        "golden_set_digest": "d",
        "reference_digest": "r",
        "judge_model": "j",
        "tool": "t",
        "tool_version": "1",
        "metric_settings": {"strictness": 1},
    },
    "citation": {"answerable": {"n": 2, "supported": 0.8, "fallback": 0.1}},
    "retrieval": {"answerable": {"hit1": 0.7, "mrr": 0.8, "refused": 0.0}},
    "cases": [{"case_id": "a1", "scores": {"faithfulness": 0.9}}],
    "aggregates": {"faithfulness": {"mean": 0.9, "scored": 1, "total": 1}},
}
NOISE = {"faithfulness": 0.1}


def changed(path: list[Any], value: Any) -> dict[str, Any]:
    new = copy.deepcopy(BASE)
    node: Any = new
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return new


def test_the_baseline_against_itself_flags_nothing() -> None:
    result = compare(BASE, BASE, NOISE)
    assert result.regressions == [] and result.review == [] and result.incompatible == []


@pytest.mark.parametrize(
    "field",
    [
        "golden_set_digest",
        "reference_digest",
        "judge_model",
        "tool_version",
        "metric_settings",
        "endpoint",
    ],
)
def test_judged_figures_are_not_compared_across_different_producers(field: str) -> None:
    new = changed(["header", field], "other")
    new["cases"][0]["scores"]["faithfulness"] = 0.1
    result = compare(BASE, new, NOISE)
    assert result.incompatible == [field]
    assert result.review == [] and result.judged == []


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (["citation", "answerable", "supported"], 0.7),
        (["citation", "answerable", "fallback"], 0.2),
        (["retrieval", "answerable", "hit1"], 0.6),
        (["retrieval", "answerable", "refused"], 0.1),
    ],
)
def test_any_drop_of_a_deterministic_metric_is_a_regression(path: list[str], value: float) -> None:
    result = compare(BASE, changed(list(path), value), NOISE)
    assert len(result.regressions) == 1 and path[-1] in result.regressions[0]


def test_an_improvement_is_not_a_regression() -> None:
    assert compare(BASE, changed(["retrieval", "answerable", "hit1"], 0.9), NOISE).regressions == []


@pytest.mark.parametrize(("score", "flagged"), [(0.85, False), (0.7, True), (1.0, False)])
def test_a_judged_difference_is_flagged_only_above_the_noise(score: float, flagged: bool) -> None:
    result = compare(BASE, changed(["cases", 0, "scores", "faithfulness"], score), NOISE)
    assert bool(result.review) is flagged


def test_a_score_that_disappears_needs_review() -> None:
    result = compare(BASE, changed(["cases", 0, "scores", "faithfulness"], None), NOISE)
    assert result.review == ["a1 faithfulness: scored 0.90 before, not scored now"]
