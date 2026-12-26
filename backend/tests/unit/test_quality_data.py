"""The shipped quality results are the archived evaluations, and nothing else (change
`ai-quality-dashboard`): every figure written by hand in the manifest is derived here again."""

import json
from pathlib import Path
from typing import Any

import pytest

from app.schemas.rag_quality import StoredResult
from app.services.rag_quality_assessment import series
from tests.evaluation.cases import golden_set_digest, load_golden_set
from tests.evaluation.judge.calibration import verify_shipped
from tests.evaluation.judge.export import JUDGED_KINDS

BACKEND = Path(__file__).resolve().parents[2]
DATA = BACKEND / "app" / "quality_data"
ARCHIVE = BACKEND.parent / "openspec" / "changes" / "archive"
RAGAS = ARCHIVE / "2026-12-23-rag-evaluation-framework" / "reports"
DEEPEVAL = ARCHIVE / "2026-12-24-deepeval-answer-correctness" / "reports"
SOURCES = {
    "ragas-baseline.json": DEEPEVAL / "ragas-baseline-quality-results.json",
    "deepeval-trial.json": DEEPEVAL / "deepeval-results.json",
}
TRACES = {
    "ragas-baseline.json": RAGAS / "baseline" / "run-20261222T233836Z-full" / "trace.json",
    "deepeval-trial.json": DEEPEVAL / "deepeval-real" / "run-20261224T014705Z-trial" / "trace.json",
}
TRIAL = (
    DEEPEVAL
    / "deepeval-real"
    / "run-20261224T014705Z-trial"
    / "2026-12-24-rag-quality-trial-deepeval.json"
)

GOLDEN_SET = Path(__file__).resolve().parents[1] / "evaluation" / "golden_set"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def manifest() -> dict[str, dict[str, Any]]:
    return {entry["file"]: entry for entry in load(DATA / "index.json")["runs"]}


# What the tests below derive for each run. A value outside this table was checked by nothing.
DERIVED = {
    "ragas-baseline.json": {"retries"},
    "deepeval-trial.json": {
        "retries",
        "controls",
        "label_agreement",
        "decision",
        "not_classified",
    },
}


def test_every_shipped_calibration_follows_from_its_shipped_runs() -> None:
    assert verify_shipped() == []


def test_each_series_has_one_baseline() -> None:
    # The entries, not `manifest()`: by file name a repeated one would disappear.
    entries = load(DATA / "index.json")["runs"]
    found = [
        series(StoredResult.model_validate_json((DATA / entry["file"]).read_text(encoding="utf-8")))
        for entry in entries
        if entry["baseline"]
    ]

    assert len(found) == 2 and len(found) == len(set(found))


def test_every_run_of_the_manifest_is_derived_from_archived_evidence() -> None:
    """A run added with hand-written facts that nothing checks fails here (TD-120 (2))."""
    underived = [name for name in manifest() if name not in SOURCES or name not in TRACES]

    assert underived == []


def test_the_manifest_lists_exactly_the_two_archived_runs() -> None:
    assert set(manifest()) == set(SOURCES)
    assert {p.name for p in DATA.glob("*.json")} == {*SOURCES, "index.json"}


@pytest.mark.parametrize("name", sorted(SOURCES))
def test_a_result_is_its_archived_source(name: str) -> None:
    assert load(DATA / name) == load(SOURCES[name])


@pytest.mark.parametrize("name", sorted(SOURCES))
def test_retries_are_the_failed_requests_of_the_trace(name: str) -> None:
    failed = sum(
        1 for entry in load(TRACES[name]) for request in entry["requests"] if "error" in request
    )
    assert manifest()[name]["presentation"]["retries"] == failed


def test_controls_and_agreement_come_from_the_trial_report() -> None:
    trial = load(TRIAL)
    drops = trial["gates"]["E6"]["control_drop"]
    cases = len(load(SOURCES["deepeval-trial.json"])["cases"])
    presentation = manifest()["deepeval-trial.json"]["presentation"]

    assert presentation["controls"] == {
        "detected": sum(1 for drop in drops.values() if drop > 0.15),
        "total": len(drops),
    }
    assert presentation["label_agreement"] == {
        "agreed": cases - len(trial["disagreements"]),
        "total": cases,
        "labels_origin": trial["labels_origin"],
    }
    assert presentation["decision"] == "go_limited"


def classifications(node: Any) -> dict[str, str]:
    """`case id -> why its errors were not classified`, wherever the report keeps them."""
    found: dict[str, str] = {}
    if isinstance(node, list):
        for item in node:
            found |= classifications(item)
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, dict) and value.get("not_classified"):
                found[key] = value["not_classified"]
            found |= classifications(value)
    return found


def test_failed_classifications_come_from_the_trial_report() -> None:
    presentation = manifest()["deepeval-trial.json"]["presentation"]

    assert presentation["not_classified"] == sorted(classifications(load(TRIAL)))
    assert presentation["not_classified"] == ["follow-08"]


def test_ragas_has_no_trial_facts() -> None:
    assert set(manifest()["ragas-baseline.json"]["presentation"]) == {"retries"}


def test_the_expected_cases_are_those_of_the_golden_set_that_are_judged() -> None:
    golden = load_golden_set(GOLDEN_SET)
    judged = [c.id for c in golden.cases if c.model and c.kind in JUDGED_KINDS]

    entries = load(DATA / "index.json")["golden_sets"]

    assert entries == [{"digest": golden_set_digest(golden.root), "judged_case_ids": judged}]
