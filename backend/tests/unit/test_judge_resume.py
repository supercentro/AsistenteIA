import json
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.judge.resume import (
    endpoint_of,
    fingerprint,
    load_earlier,
    scores_of,
    write_atomically,
    write_manifest,
)
from tests.evaluation.safety import HarnessRefusedError


def made(**more: Any) -> dict[str, str]:
    values: dict[str, Any] = {
        "input_bytes": b"input",
        "plan": {"cases": ["a"]},
        "judge_model": "m",
        "tool": "ragas",
        "tool_version": "0.4.4",
        "metric_settings": {"temperature": 0.01},
        "revision": "abc",
        "endpoint": "provider",
    }
    values.update(more)
    return fingerprint(**values)


def entry(case_id: str, metric: str, outcome: str, **more: Any) -> dict[str, Any]:
    return {"run": "pass-1", "case_id": case_id, "metric": metric, "outcome": outcome, **more}


ENTRIES: list[dict[str, Any]] = [
    entry("a", "faithfulness", "scored", score=0.5),
    entry("a", "answer_relevancy", "lost", failure="OSError"),
    entry("a", "reference_coverage", "not_sent", failure="GateClosedError"),
    entry("b", "faithfulness", "unusable", score=1.5),
]


def earlier_run(directory: Path, trace: object = ENTRIES) -> Path:
    write_manifest(directory, made())
    (directory / "trace.json").write_text(json.dumps(trace), encoding="utf-8")
    return directory


def test_scores_and_unusable_results_are_carried_over_and_say_where_from(tmp_path: Path) -> None:
    run = tmp_path / "run-1"
    run.mkdir()
    entries = load_earlier(earlier_run(run), made())
    # Lost and never sent metrics are asked again; an unusable result is final.
    assert scores_of(entries) == {
        ("pass-1", "a", "faithfulness"): 0.5,
        ("pass-1", "b", "faithfulness"): None,
    }
    assert [e["reused_from"] for e in entries] == ["run-1", "run-1"]


def test_a_resumed_run_can_be_resumed_again(tmp_path: Path) -> None:
    chained = [{**ENTRIES[0], "reused_from": "run-0"}]
    entries = load_earlier(earlier_run(tmp_path, chained), made())
    assert [e["reused_from"] for e in entries] == ["run-0"]


@pytest.mark.parametrize(
    "change",
    [
        {"input_bytes": b"other"},
        {"plan": None},
        {"judge_model": "other"},
        {"tool": "other"},
        {"tool_version": "9"},
        {"metric_settings": {}},
        {"revision": "def"},
        {"endpoint": "stand-in"},
    ],
)
def test_anything_that_differs_is_refused_and_named(tmp_path: Path, change: dict[str, Any]) -> None:
    with pytest.raises(HarnessRefusedError, match="differs"):
        load_earlier(earlier_run(tmp_path), made(**change))


@pytest.mark.parametrize("trace", [None, "not a list", [1]])
def test_a_directory_without_a_readable_record_is_refused(tmp_path: Path, trace: object) -> None:
    with pytest.raises(HarnessRefusedError):
        load_earlier(tmp_path, made())
    with pytest.raises(HarnessRefusedError):
        load_earlier(earlier_run(tmp_path, trace), made())


def test_a_real_run_states_its_revision_and_a_stand_in_is_told_apart() -> None:
    assert endpoint_of(stand_in=False, revision="abc") == "provider"
    assert endpoint_of(stand_in=True, revision="unknown") == "stand-in"
    for revision in ("unknown", "", "  "):
        with pytest.raises(HarnessRefusedError, match="revision"):
            endpoint_of(stand_in=False, revision=revision)


def test_a_file_is_replaced_whole_or_not_at_all(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "trace.json"
    write_atomically(target, "first")

    def killed(*args: object) -> None:
        raise OSError("killed")

    monkeypatch.setattr("tests.evaluation.judge.resume.os.replace", killed)
    with pytest.raises(OSError, match="killed"):
        write_atomically(target, "second")
    assert target.read_text(encoding="utf-8") == "first"
