"""Each run against the reference of its series (change `rag-regression-detection`).

Synthetic results only: nothing here is a measured figure.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from app.repositories.rag_quality_repository import RagQualityRepository
from app.schemas.rag_quality import Assessment
from app.services.rag_quality_service import RagQualityService
from tests.unit.quality_support import calibration, result, write

A, B, C = "a" * 16, "b" * 16, "c" * 16
METRIC = "ragas.faithfulness"
Cases = dict[str, float | None | str]
# one, two, three answered; abs abstains
REFERENCE: Cases = {"one": 0.9, "two": 0.6, "three": 0.3, "abs": "abstains"}


def body(run_id: str, cases: Cases, **changes: Any) -> dict[str, Any]:
    """`"abstains"` is an abstention, None a score the judge did not give."""
    built = [
        {
            "case_id": case_id,
            "kind": "answerable",
            "metrics": [
                {
                    "metric": METRIC,
                    "score": None if value is None or value == "abstains" else value,
                    "not_scored_reason": "judge failed" if value is None else None,
                }
            ],
            "error_types": [],
            "abstention": value == "abstains",
        }
        for case_id, value in cases.items()
    ]
    return result(run_id=run_id, cases=built, **changes)


def assess(
    folder: Path,
    run: Cases,
    *,
    reference: Cases = REFERENCE,
    calibrated: bool = True,
    noise: float = 0.05,
    threshold: float = 0.1,
    **changes: Any,
) -> Assessment:
    base = body(A, reference)
    entries = [calibration(base, noise=noise, threshold=threshold)] if calibrated else []
    write(folder, {"a.json": base, "b.json": body(B, run, **changes)}, calibrations=entries)
    service = RagQualityService(RagQualityRepository(folder))
    return next(r.assessment for r in service.list_runs().runs if r.run_id == B)


def test_the_reference_reads_as_reference(tmp_path: Path) -> None:
    write(tmp_path, {"a.json": body(A, REFERENCE)})

    found = RagQualityService(RagQualityRepository(tmp_path)).get_run(A).assessment

    assert (found.status, found.reference_run_id, found.calibrated) == ("reference", A, False)
    assert found.coverage_complete is None and found.metrics == []


def test_an_equal_calibrated_run_is_ok(tmp_path: Path) -> None:
    found = assess(tmp_path, REFERENCE)

    assert (found.status, found.calibrated, found.coverage_complete) == ("ok", True, True)
    assert found.reference_run_id == A


def test_better_means_do_not_hide_a_lost_answer(tmp_path: Path) -> None:
    found = assess(tmp_path, {"one": 1.0, "two": 1.0, "three": "abstains", "abs": "abstains"})

    assert found.status == "regression"
    assert found.lost_answers == ["three"] and found.missing_cases == []
    assert found.coverage_complete is True
    metric = found.metrics[0]
    assert (metric.paired_cases, metric.reference_mean, metric.run_mean) == (2, 0.75, 1.0)


def test_swapped_answers_are_a_regression_and_both_are_listed(tmp_path: Path) -> None:
    found = assess(tmp_path, {"one": 0.9, "two": 0.6, "three": "abstains", "abs": 1.0})

    assert found.status == "regression"
    assert (found.lost_answers, found.gained_answers) == (["three"], ["abs"])


def test_a_lost_answer_needs_no_calibration(tmp_path: Path) -> None:
    found = assess(tmp_path, REFERENCE | {"one": "abstains"}, calibrated=False)

    assert (found.status, found.calibrated) == ("regression", False)


def test_missing_cases_alone_are_incomplete_not_lost_answers(tmp_path: Path) -> None:
    found = assess(tmp_path, {"one": 0.9})

    assert found.status == "incomplete"
    assert found.missing_cases == ["two", "three", "abs"]
    assert found.lost_answers == [] and found.coverage_complete is False


def test_a_lost_answer_beside_a_missing_case_reports_each(tmp_path: Path) -> None:
    found = assess(tmp_path, {"one": "abstains", "two": 0.6, "abs": "abstains"})

    assert (found.status, found.coverage_complete) == ("regression", False)
    assert (found.lost_answers, found.missing_cases) == (["one"], ["three"])


def test_a_missing_score_is_incomplete(tmp_path: Path) -> None:
    found = assess(tmp_path, REFERENCE | {"two": None})

    assert found.status == "incomplete"
    assert [(g.case_id, g.metric) for g in found.lost_scores] == [("two", METRIC)]
    assert found.review_cases == []


def test_a_reference_without_scores_is_incomplete(tmp_path: Path) -> None:
    nothing: Cases = {"one": None, "two": None}

    assert assess(tmp_path, nothing, reference=nothing).status == "incomplete"


def test_the_means_use_only_the_cases_scored_on_both_sides(tmp_path: Path) -> None:
    found = assess(tmp_path, {"one": 0.9, "two": 0.6, "abs": "abstains"})

    metric = found.metrics[0]
    assert (metric.paired_cases, metric.reference_mean, metric.run_mean) == (2, 0.75, 0.75)


def test_nothing_calibrated_is_never_ok(tmp_path: Path) -> None:
    found = assess(tmp_path, REFERENCE, calibrated=False)

    assert (found.status, found.calibrated) == ("uncalibrated", False)
    assert (found.metrics[0].noise, found.metrics[0].threshold) == (None, None)


@pytest.mark.parametrize(
    "entry",
    [
        {"run_ids": ["1" * 16]},
        {"run_ids": ["1" * 16, "1" * 16]},
        {"mean_drop_threshold": 2.0},
        {"extra": "field"},
        None,
    ],
    ids=["one run", "one run twice", "out of range", "unknown field", "duplicated entry"],
)
def test_an_invalid_calibration_is_ignored_and_the_runs_served(
    tmp_path: Path, entry: dict[str, Any] | None
) -> None:
    base = body(A, REFERENCE)
    good = calibration(base)
    entries = [good, good] if entry is None else [good | entry]
    write(tmp_path, {"a.json": base, "b.json": body(B, REFERENCE)}, calibrations=entries)

    listing = RagQualityService(RagQualityRepository(tmp_path)).list_runs()

    by_id = {run.run_id: run.assessment for run in listing.runs}
    assert by_id[B].status == "uncalibrated" and listing.unreadable_count == 0


def test_a_mean_that_drops_beyond_the_threshold_is_a_regression(tmp_path: Path) -> None:
    found = assess(tmp_path, {"one": 0.7, "two": 0.4, "three": 0.1, "abs": "abstains"})

    assert found.status == "regression" and found.lost_answers == []


def test_one_case_that_drops_within_the_mean_threshold_is_for_review(tmp_path: Path) -> None:
    found = assess(tmp_path, REFERENCE | {"one": 0.75})

    assert found.status == "review"
    assert [(c.case_id, c.before, c.after) for c in found.review_cases] == [("one", 0.9, 0.75)]


def test_drops_within_the_noise_are_ok(tmp_path: Path) -> None:
    assert assess(tmp_path, REFERENCE | {"one": 0.86}).status == "ok"


def test_the_mean_threshold_is_not_applied_to_a_partial_run(tmp_path: Path) -> None:
    found = assess(tmp_path, {"one": 0.2})

    assert found.status == "incomplete"
    assert found.metrics[0].run_mean == 0.2
    assert [c.case_id for c in found.review_cases] == ["one"]


def test_another_series_is_not_comparable_and_names_the_field(tmp_path: Path) -> None:
    found = assess(tmp_path, {"one": "abstains"}, judge_model="other")

    assert (found.status, found.incompatible) == ("not_comparable", ["judge_model"])
    assert found.lost_answers == [] and found.metrics == []


def test_a_series_without_any_reference_of_its_engine(tmp_path: Path) -> None:
    write(tmp_path, {"a.json": body(A, REFERENCE)}, baselines=set())

    run = RagQualityService(RagQualityRepository(tmp_path)).list_runs().runs[0]

    assert (run.assessment.status, run.assessment.reference_run_id) == ("no_reference", None)


def test_two_references_of_one_series_are_none(tmp_path: Path) -> None:
    runs = {"a.json": body(A, REFERENCE), "b.json": body(B, REFERENCE)}
    write(tmp_path, runs | {"c.json": body(C, REFERENCE)}, baselines={"a.json", "b.json"})

    listing = RagQualityService(RagQualityRepository(tmp_path)).list_runs()

    assert {run.assessment.status for run in listing.runs} == {"no_reference"}


def test_an_unreadable_reference_never_gives_ok(tmp_path: Path) -> None:
    write(tmp_path, {"a.json": "{broken", "b.json": body(B, REFERENCE)}, baselines={"a.json"})

    listing = RagQualityService(RagQualityRepository(tmp_path)).list_runs()

    assert listing.unreadable_count == 1
    assert [run.assessment.status for run in listing.runs] == ["no_reference"]


def test_the_filter_by_engine_keeps_the_assessment(tmp_path: Path) -> None:
    write(tmp_path, {"a.json": body(A, REFERENCE), "b.json": body(B, REFERENCE)})

    runs = RagQualityService(RagQualityRepository(tmp_path)).list_runs("ragas").runs

    assert {r.assessment.status for r in runs} == {"reference", "uncalibrated"}


def test_a_new_answer_without_score_is_incomplete(tmp_path: Path) -> None:
    found = assess(tmp_path, {**REFERENCE, "abs": None})

    assert (found.status, found.coverage_complete) == ("incomplete", False)
    assert found.gained_answers == ["abs"]
    assert [(gap.case_id, gap.metric) for gap in found.lost_scores] == [("abs", METRIC)]


def test_a_reference_with_an_unscored_answer_is_never_ok(tmp_path: Path) -> None:
    found = assess(tmp_path, REFERENCE, reference={**REFERENCE, "two": None})

    assert (found.status, found.coverage_complete) == ("incomplete", False)
    assert [(gap.case_id, gap.metric) for gap in found.reference_unscored] == [("two", METRIC)]
    assert found.lost_scores == [] and found.missing_cases == []


def test_a_reference_with_fewer_cases_is_never_ok(tmp_path: Path) -> None:
    found = assess(tmp_path, {**REFERENCE, "extra": 0.0})

    assert (found.status, found.coverage_complete) == ("incomplete", False)
    assert found.reference_missing_cases == ["extra"]


def test_a_short_reference_does_not_hide_a_lost_answer(tmp_path: Path) -> None:
    found = assess(tmp_path, {**REFERENCE, "one": "abstains", "extra": 0.9})

    assert (found.status, found.lost_answers) == ("regression", ["one"])
    assert found.reference_missing_cases == ["extra"]


def test_a_case_only_another_run_of_the_series_holds_counts_too(tmp_path: Path) -> None:
    base = body(A, REFERENCE)
    runs = {
        "a.json": base,
        "b.json": body(B, REFERENCE),
        "c.json": body(C, {**REFERENCE, "extra": 0.5}),
    }
    write(tmp_path, runs, calibrations=[calibration(base, noise=0.05, threshold=0.1)])

    service = RagQualityService(RagQualityRepository(tmp_path))
    found = next(r.assessment for r in service.list_runs().runs if r.run_id == B)

    assert (found.status, found.reference_missing_cases) == ("incomplete", ["extra"])


# --- change `rag-evaluation-pipeline` -----------------------------------------------------


def absent(*pairs: tuple[str, str]) -> list[dict[str, str]]:
    return [{"case_id": case_id, "reason": reason} for case_id, reason in pairs]


def without(case_id: str) -> Cases:
    return {name: value for name, value in REFERENCE.items() if name != case_id}


def reasons(found: Assessment) -> dict[str, str]:
    return {entry.case_id: entry.reason for entry in found.absent_reasons}


def test_a_reference_answer_that_retrieves_nothing_is_lost(tmp_path: Path) -> None:
    found = assess(tmp_path, without("one"), absent=absent(("one", "retrieved_nothing")))

    assert found.status == "regression"
    assert found.lost_answers == ["one"] and found.missing_cases == []
    assert reasons(found) == {"one": "retrieved_nothing"}
    assert found.coverage_complete is True


@pytest.mark.parametrize("reason", ["answer_call_failed", "not_reproduced", "not_run"])
def test_a_technical_absence_is_a_gap_with_its_reason(tmp_path: Path, reason: str) -> None:
    found = assess(tmp_path, without("one"), absent=absent(("one", reason)))

    assert found.status == "incomplete"
    assert found.lost_answers == [] and found.missing_cases == ["one"]
    assert reasons(found) == {"one": reason}


def test_an_unrecorded_absence_has_no_reason(tmp_path: Path) -> None:
    found = assess(tmp_path, without("one"))

    assert found.missing_cases == ["one"] and found.absent_reasons == []


def test_an_abstention_of_the_reference_that_retrieves_nothing_is_a_gap(tmp_path: Path) -> None:
    found = assess(tmp_path, without("abs"), absent=absent(("abs", "retrieved_nothing")))

    assert found.lost_answers == [] and found.missing_cases == ["abs"]


def test_a_new_answer_is_for_review(tmp_path: Path) -> None:
    found = assess(tmp_path, REFERENCE | {"abs": 0.1})

    assert found.status == "review"
    assert found.gained_answers == ["abs"] and found.review_cases == []


@pytest.mark.parametrize(
    ("held", "expected"),
    [(["one", "two", "three", "abs", "four"], ["four"]), (None, [])],
)
def test_the_reference_is_checked_against_the_expected_cases(
    tmp_path: Path, held: list[str] | None, expected: list[str]
) -> None:
    base = body(A, REFERENCE)
    entries = [calibration(base, noise=0.05, threshold=0.1)]
    runs = {"a.json": base, "b.json": body(B, REFERENCE)}
    write(tmp_path, runs, calibrations=entries, expected=held)

    found = RagQualityService(RagQualityRepository(tmp_path)).list_runs()
    assessment = next(r.assessment for r in found.runs if r.run_id == B)

    assert assessment.reference_missing_cases == expected
    assert assessment.status == ("incomplete" if expected else "ok")


def test_an_unknown_golden_set_is_never_ok(tmp_path: Path) -> None:
    base = body(A, REFERENCE)
    entries = [calibration(base, noise=0.05, threshold=0.1)]
    write(tmp_path, {"a.json": base, "b.json": body(B, REFERENCE)}, calibrations=entries)
    manifest = tmp_path / "index.json"
    content = json.loads(manifest.read_text(encoding="utf-8"))
    manifest.write_text(json.dumps(content | {"golden_sets": []}), encoding="utf-8")

    found = RagQualityService(RagQualityRepository(tmp_path)).list_runs()

    assert next(r.assessment.status for r in found.runs if r.run_id == B) == "incomplete"


def test_a_calibration_of_two_runs_is_ignored(tmp_path: Path) -> None:
    base = body(A, REFERENCE)
    entry = calibration(base, run_ids=["1" * 16, "2" * 16])
    write(tmp_path, {"a.json": base, "b.json": body(B, REFERENCE)}, calibrations=[entry])

    found = RagQualityService(RagQualityRepository(tmp_path)).list_runs()

    assert next(r.assessment.status for r in found.runs if r.run_id == B) == "uncalibrated"


@pytest.mark.parametrize(
    "wrong",
    [
        absent(("one", "retrieved_nothing")),  # the case is also in the run
        absent(("four", "not_run"), ("four", "not_run")),
        absent(("four", "because")),
    ],
)
def test_a_contradictory_absence_record_is_not_served(
    tmp_path: Path, wrong: list[dict[str, str]]
) -> None:
    write(tmp_path, {"a.json": body(A, REFERENCE, absent=wrong)})

    assert RagQualityService(RagQualityRepository(tmp_path)).list_runs().unreadable_count == 1


def classed(folder: Path, reference: str, run: str, score: float = 0.9) -> Assessment:
    """One case moved from a class to another; `one` answered in both."""

    def built(run_id: str, kind: str, value: float) -> dict[str, Any]:
        held = body(run_id, {"one": 0.9, "two": "abstains" if kind == "abstention" else value})
        if kind == "partial":
            held["cases"][1]["partial_refusal"] = True
        return held

    base = built(A, reference, 0.9)
    write(folder, {"a.json": base, "b.json": built(B, run, score)}, [calibration(base)])
    service = RagQualityService(RagQualityRepository(folder))
    return next(r.assessment for r in service.list_runs().runs if r.run_id == B)


@pytest.mark.parametrize(
    ("reference", "run", "status", "lost", "gained"),
    [
        ("answered", "partial", "regression", ["two"], []),
        ("answered", "abstention", "regression", ["two"], []),
        ("partial", "abstention", "regression", ["two"], []),
        ("abstention", "partial", "review", [], ["two"]),
        ("partial", "answered", "review", [], ["two"]),
        ("partial", "partial", "ok", [], []),
    ],
)
def test_classes_rank_answered_over_partial_over_abstention(
    tmp_path: Path, reference: str, run: str, status: str, lost: list[str], gained: list[str]
) -> None:
    found = classed(tmp_path, reference, run)

    assert (found.status, found.lost_answers, found.gained_answers) == (status, lost, gained)
    assert found.partial_refusals == (["two"] if lost and run == "partial" else [])
    assert found.metrics[0].paired_cases == (2 if reference == run == "partial" else 1)
