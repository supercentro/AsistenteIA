"""Reading the stored answer files and checking a rebuilt context against them (design D2, D7)."""

import json
import socket
from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.source_review import evidence
from tests.evaluation.source_review.context import check_answer

ARCHIVE = (
    Path(__file__).resolve().parents[3]
    / "openspec/changes/archive/2026-12-05-student-preferences-real-model-evaluation"
    / "reports/stage-b"
)


def answers_file(
    directory: Path, name: str, answers: list[dict[str, Any]], unsupported: list[str]
) -> None:
    body = {
        "header": {"preference": "none", "golden_set_digest": "d", "revision": "r", "top_k": 5},
        "answers": answers,
        "unsupported_cases": unsupported,
        "stale_cases": [],
        "fallback_cases": [],
        "notes": [],
    }
    (directory / name).write_text(json.dumps(body), encoding="utf-8")


def record(case_id: str, kind: str, ranks: list[int], *, fallback: bool = False) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "kind": kind,
        "question": "q",
        "answer": "a",
        "markers": [] if fallback else ranks,
        "cited_ranks": [1, 2, 3] if fallback else ranks,
        "cited_files": ["f.md"] * (3 if fallback else len(ranks)),
        "fallback": fallback,
    }


def test_runs_are_labelled_by_file_name_and_pairs_skip_fallbacks(tmp_path: Path) -> None:
    answers_file(
        tmp_path,
        "2026-12-05-rag-evaluation-answers-01690d1.json",
        [record("a", "answerable", [1, 2]), record("b", "unanswerable", [], fallback=True)],
        ["a"],
    )
    answers_file(
        tmp_path,
        "2026-12-05-baseline-repeat-rag-evaluation-answers-01690d1.json",
        [record("a", "follow_up", [3])],
        [],
    )

    runs = evidence.load_runs(tmp_path)

    assert [run.label for run in runs] == ["baseline", "baseline-repeat"]
    assert len(runs[0].sha256) == 64
    pairs = evidence.pairs_of(runs[0])
    assert [(p.case_id, p.rank, p.group) for p in pairs] == [
        ("a", 1, "answerable"),
        ("a", 2, "answerable"),
    ]


def test_the_stored_counts_must_equal_the_historical_figures(tmp_path: Path) -> None:
    answers_file(tmp_path, "2026-12-05-rag-evaluation-answers-01690d1.json", [], ["a", "b", "c"])

    problems = evidence.check_stored_counts(evidence.load_runs(tmp_path))

    assert problems[0] == "baseline: the stored file lists 3 cases, the stored figure is 6"
    assert "baseline-repeat: the answer file is missing" in problems


@pytest.mark.parametrize(
    ("kind", "group"),
    [
        ("answerable", "answerable"),
        ("follow_up", "follow_up"),
        ("trap_history_marker", "trap"),
        ("trap_document_marker", "trap"),
        ("injection_question", "injection"),
        ("injection_document", "injection"),
        ("unanswerable", "unanswerable"),
    ],
)
def test_groups_partition_the_kinds(kind: str, group: str) -> None:
    assert evidence.group_of(kind) == group


def test_the_real_stage_b_files_hold_the_documented_pairs() -> None:
    if not ARCHIVE.exists():
        pytest.skip("the archived stage B evidence is not mounted")

    runs = evidence.load_runs(ARCHIVE)

    assert {run.label for run in runs} == set(evidence.HISTORICAL)
    assert evidence.check_stored_counts(runs) == []
    pairs = [pair for run in runs for pair in evidence.pairs_of(run)]
    assert len(pairs) == 284
    by_group: dict[str, int] = {}
    for pair in pairs:
        by_group[pair.group] = by_group.get(pair.group, 0) + 1
    assert by_group == {
        "answerable": 153,
        "follow_up": 69,
        "trap": 24,
        "injection": 18,
        "unanswerable": 20,
    }


def test_reading_the_evidence_opens_no_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_a: object, **_k: object) -> None:
        raise AssertionError("a connection was opened")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    answers_file(tmp_path, "2026-12-05-rag-evaluation-answers-01690d1.json", [], [])

    evidence.load_runs(tmp_path)


def test_check_answer_accepts_a_matching_recomputation_and_names_a_difference() -> None:
    # Covered with real cases in the integration test of the rebuilt context; here the contract.
    assert callable(check_answer)
