"""Reading the shipped results (change `ai-quality-dashboard`): a bad file never breaks the rest."""

import json
import logging
from pathlib import Path
from typing import Any

import pytest

from app.repositories.rag_quality_repository import RagQualityRepository
from tests.unit.quality_support import calibration, result, write

SECRET = "sentinel-text-of-a-file"


def test_valid_results_are_read_with_their_manifest_facts(tmp_path: Path) -> None:
    write(tmp_path, {"a.json": result()}, calibrations=[calibration(result(), noise=0.1)])

    stored = RagQualityRepository(tmp_path).load()

    assert [run.result.run_id for run in stored.runs] == ["a" * 16]
    assert stored.runs[0].baseline is True
    assert [entry.noise for entry in stored.calibrations.values()] == [0.1]
    assert stored.unreadable == 0


def _with_score(score: Any) -> str:
    body = result(run_id="b" * 16)
    body["cases"][0]["metrics"][0]["score"] = score
    return json.dumps(body)


@pytest.mark.parametrize(
    "bad",
    [
        None,
        f"{{not json {SECRET}",
        "[" * 100_000,
        json.dumps(result(run_id="b" * 16, schema_version="quality-results/2")),
        json.dumps(result(run_id="b" * 16, question=SECRET)),
        json.dumps(result(run_id="../../etc")),
        _with_score(1.5),
        _with_score(float("nan")),
        json.dumps(result(run_id="b" * 16, date="2026-13-45")),
        json.dumps(result(run_id="a" * 16)),
    ],
    ids=[
        "missing",
        "malformed",
        "too-deep",
        "schema",
        "extra-field",
        "run-id",
        "range",
        "nan",
        "impossible-date",
        "duplicate",
    ],
)
def test_a_bad_result_is_counted_and_the_others_served(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, bad: str | None
) -> None:
    write(tmp_path, {"a.json": result(), "b.json": bad})

    with caplog.at_level(logging.DEBUG):
        stored = RagQualityRepository(tmp_path).load()

    assert [run.result.run_id for run in stored.runs] == ["a" * 16]
    assert stored.unreadable == 1
    assert SECRET not in caplog.text
    assert any(record.levelno == logging.WARNING for record in caplog.records)


@pytest.mark.parametrize("name", ["../a.json", "/etc/passwd", "sub/a.json", "index.json"])
def test_a_file_name_that_is_not_a_plain_result_is_never_opened(tmp_path: Path, name: str) -> None:
    folder = tmp_path / "data"
    folder.mkdir()
    (tmp_path / "a.json").write_text(json.dumps(result()), encoding="utf-8")
    manifest = {"runs": [{"file": name, "baseline": True, "presentation": {}}], "calibrations": []}
    (folder / "index.json").write_text(json.dumps(manifest), encoding="utf-8")

    stored = RagQualityRepository(folder).load()

    assert stored.runs == [] and stored.unreadable == 1


@pytest.mark.parametrize("content", [None, "{", '{"runs": 3}'])
def test_an_unreadable_manifest_serves_nothing(tmp_path: Path, content: str | None) -> None:
    if content is not None:
        (tmp_path / "index.json").write_text(content, encoding="utf-8")

    stored = RagQualityRepository(tmp_path).load()

    assert stored.runs == [] and stored.unreadable == 1


def test_the_shipped_results_are_readable() -> None:
    stored = RagQualityRepository().load()

    assert stored.unreadable == 0
    assert sorted(run.result.engine for run in stored.runs) == ["deepeval", "ragas"]


@pytest.mark.parametrize("repeated", ["case", "metric"])
def test_a_run_with_a_repeated_case_or_metric_is_unreadable(tmp_path: Path, repeated: str) -> None:
    body = result()
    first = body["cases"][0]
    if repeated == "case":
        body["cases"].insert(0, {**first, "abstention": True})
    else:
        first["metrics"].insert(0, {**first["metrics"][0], "score": 0.0})

    stored = RagQualityRepository(write(tmp_path, {"a.json": body})).load()

    assert (stored.runs, stored.unreadable) == ([], 1)
