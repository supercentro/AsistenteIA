"""What a pipeline result records, and how it is assessed (change `rag-evaluation-pipeline`)."""

import json
from pathlib import Path
from typing import Any

import pytest

from app.schemas.rag_quality import StoredResult
from tests.evaluation.judge.pipeline_results import absent_cases, assess_new
from tests.evaluation.judge.results import convert
from tests.evaluation.safety import HarnessRefusedError
from tests.unit.quality_support import result, write

EXPECTED = ["answered", "empty", "failed", "unreproduced", "never"]


def test_each_absent_case_states_its_reason() -> None:
    report = {
        "answers": [{"case_id": "answered"}, {"case_id": "unreproduced"}],
        "unsent_cases": ["empty"],
        "failed_cases": ["failed"],
    }
    scoring = {
        "cases": [{"case_id": "answered"}],
        "excluded": [{"case_id": "unreproduced", "reason": "not reproduced: markers"}],
    }

    found = absent_cases(EXPECTED, report, scoring)

    assert {item["case_id"]: item["reason"] for item in found} == {
        "empty": "retrieved_nothing",
        "failed": "answer_call_failed",
        "unreproduced": "not_reproduced",
        "never": "not_run",
    }


def scoring_report() -> bytes:
    header: dict[str, Any] = dict.fromkeys(
        ["tool", "tool_version", "judge_model", "generator_model", "golden_set_version",
         "golden_set_digest", "reference_version", "reference_digest", "revision", "endpoint"],
        "x",
    )  # fmt: skip
    header |= {"tool": "ragas", "date": "2026-01-02", "metric_settings": {}}
    body = {
        "header": header,
        "cases": [],
        "aggregates": {},
        "requests": 0,
        "judge_tokens": {"input": 0, "output": 0},
    }
    return json.dumps(body).encode("utf-8")


def test_the_results_carry_the_absences_and_the_configuration() -> None:
    absent = [{"case_id": "empty", "reason": "retrieved_nothing"}]

    converted = convert(scoring_report(), absent=absent, configuration="f" * 64)

    stored = StoredResult.model_validate_json(json.dumps(converted))
    assert stored.configuration == "f" * 64
    assert [(a.case_id, a.reason) for a in stored.absent] == [("empty", "retrieved_nothing")]


def test_results_without_them_are_as_before() -> None:
    converted = convert(scoring_report())

    assert "absent" not in converted and "configuration" not in converted


def test_new_results_are_assessed_against_the_published_reference(tmp_path: Path) -> None:
    published = write(tmp_path, {"a.json": result()})
    lost: dict[str, Any] = result(run_id="b" * 16)
    lost["cases"][0]["abstention"] = True
    new = tmp_path / "new-ragas.json"
    new.write_text(json.dumps(lost), encoding="utf-8")

    (found,) = assess_new([new], published)

    assert found["run_id"] == "b" * 16
    assert found["assessment"]["status"] == "regression"
    assert found["assessment"]["lost_answers"] == ["one"]


def test_an_unreadable_new_result_is_refused(tmp_path: Path) -> None:
    published = write(tmp_path, {"a.json": result()})
    new = tmp_path / "new.json"
    new.write_text("{}", encoding="utf-8")

    with pytest.raises(HarnessRefusedError):
        assess_new([new], published)
