"""Characterization of `run_evaluation` before its setup is extracted (change
`source-attribution-offline-evaluation`, task 1.2).

The expected value was recorded from the harness as it was, with the fake embedder and the fake
model on the tiny fixture of `test_evaluation_harness`. It freezes what the six stage B reports were
produced with: which blocks each case retrieves (file, index, similarity), with which history, and
what the report says about them. The extraction of the setup must not change a single value.
"""

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pytest

from app.services import rag_service as rag_module
from tests.integration import test_evaluation_harness as harness

golden_dir = harness.golden_dir  # the fixture of the harness tests, reused
run = harness.run

EXPECTED_PATH = Path(__file__).with_name("evaluation_characterization.json")


def observed(clean_db: str, golden_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    retrievals: list[dict[str, Any]] = []
    original_prepare = rag_module.RAGService.prepare

    def spy_prepare(self: Any, **kwargs: Any) -> Any:
        context = original_prepare(self, **kwargs)
        retrievals.append(
            {
                "question": kwargs["message"],
                "has_conversation": kwargs["conversation_id"] is not None,
                "denied": context is None,
                "chunks": []
                if context is None
                else [
                    [c.document_filename, c.chunk_index, round(c.similarity, 6)]
                    for c in context.chunks
                ],
                "history": [] if context is None else [m["content"] for m in context.history],
            }
        )
        return context

    monkeypatch.setattr(rag_module.RAGService, "prepare", spy_prepare)
    report = run(clean_db, golden_dir)
    return {
        "retrievals": retrievals,
        "rows": [asdict(row) for row in report.rows],
        "answers": [
            [a.case_id, a.kind, a.answer, a.markers, a.cited_ranks, a.cited_files, a.fallback]
            for a in report.answers
        ],
        "fallback_cases": report.fallback_cases,
        "unsupported_cases": report.unsupported_cases,
        "stale_cases": report.stale_cases,
        "isolation_violations": report.isolation_violations,
        "problems": report.problems,
        "notes": report.notes,
        "model_calls": report.header.model_calls,
    }


def test_the_retrieval_and_the_report_of_the_fixture_do_not_change(
    clean_db: str,
    golden_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    value = observed(clean_db, golden_dir, monkeypatch)
    assert value == json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
