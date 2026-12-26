"""Figures and comparisons of the quality results (change `ai-quality-dashboard`)."""

import ast
from pathlib import Path
from typing import Any

import pytest

from app.core.errors import NotFoundError, SameRunComparisonError
from app.repositories.rag_quality_repository import RagQualityRepository
from app.schemas.rag_quality import StoredResult
from app.services.rag_quality_assessment import producer_fields
from app.services.rag_quality_service import RagQualityService
from tests.evaluation.judge.comparison import PRODUCER_FIELDS, compare
from tests.unit.quality_support import calibration, result, write

A, B = "a" * 16, "b" * 16


def service(
    folder: Path, *runs: dict[str, Any], noise: dict[str, float] | None = None
) -> RagQualityService:
    entries = [calibration(runs[0], metric, noise=value) for metric, value in (noise or {}).items()]
    write(folder, {f"{index}.json": run for index, run in enumerate(runs)}, calibrations=entries)
    return RagQualityService(RagQualityRepository(folder))


def scored(body: dict[str, Any], case_id: str, score: float | None) -> dict[str, Any]:
    case = next(case for case in body["cases"] if case["case_id"] == case_id)
    case["metrics"][0]["score"] = score
    case["metrics"][0]["not_scored_reason"] = None if score is not None else "judge failed"
    return body


def test_the_shipped_figures() -> None:
    listing = RagQualityService(RagQualityRepository()).list_runs()

    by_engine = {run.engine: run for run in listing.runs}
    assert [run.engine for run in listing.runs] == ["deepeval", "ragas"]  # newest first
    for run in listing.runs:
        assert (run.case_count, run.answered_count, run.abstention_count) == (32, 28, 4)
        assert run.generation_latency_ms is None and run.is_baseline
    ragas, deepeval = by_engine["ragas"], by_engine["deepeval"]
    assert (ragas.requests, ragas.judge_tokens.input, ragas.retries) == (160, 124341, 0)
    assert (deepeval.requests, deepeval.judge_tokens.output, deepeval.retries) == (91, 4664, 2)
    assert round(ragas.aggregates["ragas.faithfulness"].mean or 0, 2) == 0.98
    assert round(deepeval.aggregates["deepeval.correctness"].mean or 0, 3) == 0.989
    assert deepeval.decision == "go_limited" and ragas.controls is None


def test_the_shipped_runs_are_references_and_nothing_is_calibrated() -> None:
    runs = RagQualityService(RagQualityRepository()).list_runs().runs

    assert [(r.assessment.status, r.assessment.calibrated) for r in runs] == [
        ("reference", False),
        ("reference", False),
    ]
    assert [r.assessment.reference_run_id for r in runs] == [r.run_id for r in runs]


def test_an_engine_filter_and_the_count_of_unscored(tmp_path: Path) -> None:
    quality = service(tmp_path, scored(result(), "two", None), result("deepeval", B))

    assert [run.engine for run in quality.list_runs("deepeval").runs] == ["deepeval"]
    assert quality.list_runs("ragas").runs[0].not_scored_count == 1


def test_the_score_of_a_deepeval_abstention_is_withheld_and_a_ragas_one_is_not(
    tmp_path: Path,
) -> None:
    quality = service(tmp_path, result(), result("deepeval", B))

    ragas = {case.case_id: case.metrics[0] for case in quality.get_run(A).cases}
    deepeval = {case.case_id: case.metrics[0] for case in quality.get_run(B).cases}

    assert (ragas["abs"].score, ragas["abs"].withheld) == (0.2, None)
    assert (deepeval["abs"].score, deepeval["abs"].withheld) == (None, "abstention")
    assert deepeval["one"].score == 1.0
    assert quality.list_runs("deepeval").runs[0].not_scored_count == 0


def test_no_classification_is_told_apart_from_no_error() -> None:
    quality = RagQualityService(RagQualityRepository())
    runs = {run.engine: run.run_id for run in quality.list_runs().runs}

    ragas = {c.case_id: c.classification for c in quality.get_run(runs["ragas"]).cases}
    deepeval = {c.case_id: c.classification for c in quality.get_run(runs["deepeval"]).cases}

    assert set(ragas.values()) == {"not_performed"}
    assert deepeval.pop("follow-08") == "not_classified"
    assert set(deepeval.values()) == {"recorded"}


def test_a_deepeval_case_that_becomes_an_abstention_is_not_listed_as_lost(tmp_path: Path) -> None:
    new = result("deepeval", B)
    new["cases"][0]["abstention"] = True

    changes = service(tmp_path, result("deepeval"), new).compare(A, B).changes

    assert [change.case_id for change in changes] == []


def test_unknown_run(tmp_path: Path) -> None:
    with pytest.raises(NotFoundError):
        service(tmp_path, result()).get_run(B)


def test_the_same_run_twice_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SameRunComparisonError):
        service(tmp_path, result()).compare(A, A)


@pytest.mark.parametrize(
    ("field", "change"),
    [
        ("engine_version", {"engine_version": "2.0"}),
        ("judge_model", {"judge_model": "other"}),
        ("golden_set_digest", {"golden_set": {"version": "v1", "digest": "other"}}),
        ("reference_digest", {"references": {"version": "r1", "digest": "other"}}),
        ("metric_settings", {"metric_settings": {"temperature": "1"}}),
        ("endpoint", {"endpoint": "stand-in"}),
    ],
)
def test_incompatible_runs_name_the_field_and_hold_no_difference(
    tmp_path: Path, field: str, change: dict[str, Any]
) -> None:
    answer = service(tmp_path, result(), result(run_id=B, **change)).compare(A, B)

    assert answer.incompatible == [field]
    assert answer.metrics == [] and answer.changes == []


def test_different_engines_are_never_compared(tmp_path: Path) -> None:
    answer = service(tmp_path, result(), result("deepeval", B)).compare(A, B)

    assert "engine" in answer.incompatible and answer.metrics == [] and answer.changes == []


@pytest.mark.parametrize(
    ("after", "noise", "listed"),
    [(0.5, 0.0, False), (0.6, 0.1, False), (0.7, 0.1, True), (None, 1.0, True)],
)
def test_a_case_is_listed_for_review_above_the_noise_or_when_lost(
    tmp_path: Path, after: float | None, noise: float, listed: bool
) -> None:
    new = scored(result(run_id=B), "two", after)
    quality = service(tmp_path, result(), new, noise={"ragas.faithfulness": noise})

    changes = quality.compare(A, B).changes

    assert [(c.case_id, c.before, c.after) for c in changes] == (
        [("two", 0.5, after)] if listed else []
    )


def test_a_case_missing_from_the_new_run_is_listed(tmp_path: Path) -> None:
    new = result(run_id=B)
    new["cases"] = new["cases"][:1]

    changes = service(tmp_path, result(), new).compare(A, B).changes

    assert [c.case_id for c in changes] == ["two", "abs"]


def test_deepeval_abstentions_take_no_part(tmp_path: Path) -> None:
    new = scored(result("deepeval", B), "abs", 1.0)

    changes = service(tmp_path, result("deepeval"), new).compare(A, B).changes

    assert changes == []


def test_the_review_list_is_the_one_of_the_harness(tmp_path: Path) -> None:
    """The rule is written again in `app/` (design, decision 4): both must agree."""
    new = scored(scored(result(run_id=B), "one", 0.7), "two", None)
    noise = {"ragas.faithfulness": 0.05}

    def harness_report(body: dict[str, Any]) -> dict[str, Any]:
        return {
            "header": {},
            "cases": [
                {
                    "case_id": case["case_id"],
                    "scores": {m["metric"]: m["score"] for m in case["metrics"]},
                }
                for case in body["cases"]
            ],
        }

    expected = compare(harness_report(result()), harness_report(new), noise).review
    changes = service(tmp_path, result(), new, noise=noise).compare(A, B).changes

    assert [line.split()[0] for line in expected] == [c.case_id for c in changes]


@pytest.mark.parametrize(
    ("change", "shared"),
    [
        (
            {"date": "2026-02-03", "revision": "def", "judge_tokens": {"input": 1, "output": 1}},
            True,
        ),
        ({"engine_version": "2.0"}, False),
        ({"judge_model": "other"}, False),
        ({"golden_set": {"version": "v1", "digest": "other"}}, False),
        ({"references": {"version": "r1", "digest": "other"}}, False),
        ({"metric_settings": {"temperature": "1"}}, False),
        ({"endpoint": "stand-in"}, False),
    ],
)
def test_two_runs_share_a_series_exactly_when_they_are_comparable(
    tmp_path: Path, change: dict[str, Any], shared: bool
) -> None:
    quality = service(tmp_path, result(), result(run_id=B, **change))

    first, second = quality.list_runs().runs

    assert (first.series == second.series) is shared
    assert (quality.compare(A, B).incompatible == []) is shared


def test_a_setting_of_another_type_is_not_the_same_setting(tmp_path: Path) -> None:
    first = result(metric_settings={"retries": 1})
    second = result(run_id=B, metric_settings={"retries": 1.0})
    quality = service(tmp_path, first, second)

    one, other = quality.list_runs().runs

    assert one.series != other.series
    assert quality.compare(A, B).incompatible == ["metric_settings"]


def test_runs_of_different_engines_never_share_a_series(tmp_path: Path) -> None:
    first, second = service(tmp_path, result(), result("deepeval", B)).list_runs().runs

    assert first.series != second.series


def test_a_compared_mean_says_what_it_covers(tmp_path: Path) -> None:
    new = scored(result(run_id=B), "two", None)
    new["aggregates"] = {"ragas.faithfulness": {"mean": 1.0, "scored": 1, "total": 2}}

    [metric] = service(tmp_path, result(), new).compare(A, B).metrics

    assert (metric.baseline_scored, metric.baseline_total) == (2, 2)
    assert (metric.run_scored, metric.run_total) == (1, 2)
    assert metric.same_cases is False


def test_equal_counts_over_other_cases_are_not_the_same_cases(tmp_path: Path) -> None:
    new = result(run_id=B)
    new["cases"][1]["case_id"] = "three"

    [metric] = service(tmp_path, result(), new).compare(A, B).metrics

    assert metric.run_scored == metric.baseline_scored
    assert metric.same_cases is False


def test_abstentions_do_not_change_the_compared_cases(tmp_path: Path) -> None:
    new = scored(result(run_id=B), "abs", None)

    [metric] = service(tmp_path, result(), new).compare(A, B).metrics

    assert metric.same_cases is True


def test_a_metric_missing_from_the_new_run_has_no_coverage(tmp_path: Path) -> None:
    new = result(run_id=B, aggregates={})

    [metric] = service(tmp_path, result(), new).compare(A, B).metrics

    assert (metric.run_mean, metric.run_scored, metric.run_total) == (None, None, None)


def test_the_service_and_the_harness_name_the_same_producer_fields() -> None:
    """The harness calls the engine `tool`."""
    harness = {"tool": "engine", "tool_version": "engine_version"}
    ours = producer_fields(StoredResult.model_validate(result()))

    assert set(ours) == {harness.get(name, name) for name in PRODUCER_FIELDS}


def test_the_quality_path_imports_no_model_client_or_harness() -> None:
    app = Path(__file__).resolve().parents[2] / "app"
    files = [
        app / "services" / "rag_quality_service.py",
        app / "repositories" / "rag_quality_repository.py",
        app / "api" / "v1" / "endpoints" / "rag_quality.py",
        app / "schemas" / "rag_quality.py",
    ]
    imported = set()
    for file in files:
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                imported.add(node.module or "")
            elif isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)

    banned = ("llm", "genai", "langchain", "ragas", "deepeval", "tests", "httpx", "requests")
    assert not {name for name in imported for word in banned if word in name.split(".")}
    assert not {name for name in imported if "llm_service" in name}
