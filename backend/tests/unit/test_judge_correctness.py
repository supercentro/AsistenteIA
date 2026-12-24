"""Correctness scoring, error types, labels and their reuse."""

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.judge.correctness import (
    CORRECTNESS,
    ERROR_BELOW,
    EVALUATION_STEPS,
    disagreements,
    load_labels,
    load_plan,
    origin_statement,
)
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.resume import load_earlier, scores_of, types_of, write_manifest
from tests.evaluation.judge.scoring import ScoringReport, run_scoring
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.correctness_support import ABSTENTION, PLAN, WRONG, Judge
from tests.unit.judge_support import case, scoring_input


def score(judge: Judge, *cases: Any, cap: int = 20, **more: Any) -> ScoringReport:
    judge.gate = RequestGate(cap)
    return asyncio.run(
        run_scoring(
            scoring_input(*cases),
            judge,
            judge.gate,
            date="2026-12-23",
            revision="abc",
            profile=CORRECTNESS,
            **more,
        )  # fmt: skip
    )


def test_a_correct_answer_costs_one_request_and_gets_no_type() -> None:
    judge = Judge()
    report = score(judge, case("a1"))
    assert report.cases[0].scores == {"correctness": 1.0}
    assert report.requests == 1 and not judge.classified and report.errors == {}


def test_the_judge_gets_the_answer_without_footer_or_markers() -> None:
    judge = Judge()
    score(judge, case("a1", answer="Identifica cada fila [1].\n\nFuente: bd.md"))
    assert judge.sent[0].answer == "Identifica cada fila."


def test_a_low_score_is_typed_with_one_more_request() -> None:
    report = score(Judge(), case("a1", answer=WRONG))
    assert report.errors == {"a1": {"types": ["contradiction"], "not_classified": ""}}
    assert report.requests == 2


def test_an_abstention_with_a_reference_is_typed_by_rule() -> None:
    judge = Judge()
    report = score(judge, case("a1", answer=ABSTENTION))
    assert report.errors["a1"]["types"] == ["wrong_abstention"]
    assert report.requests == 1 and not judge.classified


@pytest.mark.parametrize("answer", [["made_up"], [], RuntimeError("boom")])
def test_a_missing_classification_keeps_the_score(answer: Any) -> None:
    report = score(Judge(types=answer), case("a1", answer=WRONG))
    assert report.cases[0].scores == {"correctness": 0.3}
    assert report.errors["a1"]["types"] == [] and report.errors["a1"]["not_classified"]


def test_the_cap_cuts_the_classification_not_the_score() -> None:
    report = score(Judge(), case("a1", answer=WRONG), cap=1)
    assert report.cases[0].scores == {"correctness": 0.3}
    assert "cap of 1" in report.errors["a1"]["not_classified"]


def test_without_a_reference_nothing_is_requested() -> None:
    report = score(Judge(), case("a1", reference=None))
    assert report.requests == 0 and report.cases[0].scores == {"correctness": None}


def test_a_score_outside_the_range_is_not_scored() -> None:
    judge = Judge()
    judge._values = {"correctness": 1.5}
    report = score(judge, case("a1"))
    assert report.cases[0].scores == {"correctness": None} and report.errors == {}


def test_the_settings_of_the_metric_are_recorded() -> None:
    report = score(Judge(), case("a1"))
    settings = report.header["metric_settings"]
    assert settings["evaluation_steps"] == list(EVALUATION_STEPS)
    assert settings["error_below"] == ERROR_BELOW == 0.8
    assert "correctness" in report.note


def test_earlier_types_are_reused_without_a_request(tmp_path: Path) -> None:
    trace = [
        {"run": "", "case_id": "a1", "metric": "correctness", "score": 0.3, "outcome": "scored"},
        {"run": "", "case_id": "a1", "metric": "error_types", "types": ["omission"],
         "outcome": "scored"},
    ]  # fmt: skip
    write_manifest(tmp_path, {"tool": "x"})
    (tmp_path / "trace.json").write_text(json.dumps(trace), encoding="utf-8")
    entries = load_earlier(tmp_path, {"tool": "x"})
    assert scores_of(entries) == {("", "a1", "correctness"): 0.3}
    judge = Judge()
    report = score(
        judge, case("a1", answer=WRONG),
        earlier=scores_of(entries), earlier_types=types_of(entries),
    )  # fmt: skip
    assert report.requests == 0 and report.errors["a1"]["types"] == ["omission"]


def labels_file(tmp_path: Path, labels: dict[str, str]) -> Path:
    path = tmp_path / "labels.json"
    path.write_text(json.dumps({"origin": "ai_assisted", "labels": labels}), encoding="utf-8")
    return path


def test_every_case_needs_a_valid_label(tmp_path: Path) -> None:
    good = labels_file(tmp_path, {"a1": "correct"})
    assert load_labels(good, {"a1"}) == {"a1": "correct"}
    for labels in ({}, {"a1": "bien"}):
        with pytest.raises(HarnessRefusedError, match="a1"):
            load_labels(labels_file(tmp_path, labels), {"a1"})
    with pytest.raises(HarnessRefusedError):
        load_labels(tmp_path / "absent.json", {"a1"})


def test_disagreements_go_both_ways() -> None:
    labels = {"a": "correct", "b": "incorrect", "c": "partial", "d": "correct", "e": "correct"}
    scores = {"a": 0.5, "b": 0.9, "c": 0.8, "d": 0.8, "e": None}
    assert [row["case_id"] for row in disagreements(scores, labels)] == ["a", "b", "c"]


def test_the_committed_plan_is_approved_with_four_controls_of_each_type() -> None:
    plan = load_plan(Path(__file__).resolve().parents[1] / "evaluation/deepeval_plan_v0_2.json")
    kinds = [control["type"] for control in plan["controls"].values()]
    assert plan["status"] == "approved"
    assert sorted(set(kinds)) == ["contradiction", "omission", "unsupported_addition"]
    assert all(kinds.count(kind) == 4 for kind in set(kinds))


def test_a_plan_with_an_unknown_error_type_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "plan.json"
    path.write_text(
        json.dumps({**PLAN, "controls": {"a1": {"type": "typo", "answer": "x"}}}), encoding="utf-8"
    )
    with pytest.raises(HarnessRefusedError, match="known type"):
        load_plan(path)


def test_only_final_classifications_are_reused(tmp_path: Path) -> None:
    def entry(case_id: str, outcome: str, types: list[str]) -> dict[str, Any]:
        return {
            "run": "", "case_id": case_id, "metric": "error_types",
            "outcome": outcome, "types": types,
        }  # fmt: skip

    write_manifest(tmp_path, {"tool": "x"})
    trace = [
        entry("kept", "unusable", []),
        entry("invalid", "scored", ["made_up"]),
        entry("lost", "lost", []),
    ]
    (tmp_path / "trace.json").write_text(json.dumps(trace), encoding="utf-8")
    assert types_of(load_earlier(tmp_path, {"tool": "x"})) == {("", "kept"): []}


@pytest.mark.parametrize("origin", [None, "", "reviewed"])
def test_labels_must_state_a_known_origin(tmp_path: Path, origin: str | None) -> None:
    path = tmp_path / "labels.json"
    body: dict[str, Any] = {"labels": {"a1": "correct"}}
    if origin is not None:
        body["origin"] = origin
    path.write_text(json.dumps(body), encoding="utf-8")
    with pytest.raises(HarnessRefusedError, match="origin"):
        load_labels(path, {"a1"})


def test_only_human_labels_are_reported_as_human_validation() -> None:
    assert "not a human validation" in origin_statement("ai_assisted")
    assert "not a human validation" not in origin_statement("human")
    assert "none" in origin_statement(None)
