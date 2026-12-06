"""The retrieved blocks of a run are rebuilt offline and checked against what the run stored.

Fake embedder, fake model, isolated test database (change `source-attribution-offline-evaluation`,
design D2). The language model is never reached while the context is rebuilt.
"""

import socket
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pytest

from app.rag.embedder import FakeEmbedder
from app.services import rag_service as rag_module
from tests.evaluation.cases import load_golden_set
from tests.evaluation.source_review.context import check_answer, rebuild_contexts
from tests.integration import test_evaluation_harness as harness
from tests.integration.helpers import build_settings
from tests.sql_support import count

golden_dir = harness.golden_dir  # the fixture of the harness tests, reused
run = harness.run


def rebuild(url: str, golden_dir: Path) -> Any:
    settings = build_settings(url, chat_top_k=5, chat_relevance_threshold=0.1)
    return rebuild_contexts(url, settings, load_golden_set(golden_dir), FakeEmbedder())


def test_the_rebuilt_context_reproduces_the_stored_answers(
    clean_db: str,
    golden_dir: Path,
) -> None:
    report = run(clean_db, golden_dir)
    golden = load_golden_set(golden_dir)
    contexts, _texts, _fixture = rebuild(clean_db, golden_dir)
    by_id = {case.id: case for case in golden.cases}

    assert report.answers, "the fixture must have answers to check"
    for record in report.answers:
        problem = check_answer(
            by_id[record.case_id],
            asdict(record),
            contexts[record.case_id],
            unsupported_stored=record.case_id in report.unsupported_cases,
            stale_stored=record.case_id in report.stale_cases,
            fallback_stored=record.case_id in report.fallback_cases,
        )
        assert problem is None, problem


def test_a_difference_in_the_stored_run_is_named(clean_db: str, golden_dir: Path) -> None:
    report = run(clean_db, golden_dir)
    golden = load_golden_set(golden_dir)
    contexts, _texts, _fixture = rebuild(clean_db, golden_dir)
    case = {c.id: c for c in golden.cases}[report.answers[0].case_id]
    record = asdict(report.answers[0])
    flags = {"unsupported_stored": False, "stale_stored": False, "fallback_stored": False}

    changed_files = {**record, "cited_files": ["other.md"] * len(record["cited_ranks"])}
    assert check_answer(case, changed_files, contexts[case.id], **flags) == "the cited files differ"
    changed_markers = {**record, "markers": [1, 2, 3]}
    assert check_answer(case, changed_markers, contexts[case.id], **flags) == "the markers differ"
    assert (
        check_answer(case, record, contexts[case.id], **{**flags, "unsupported_stored": True})
        == "the unsupported flag differs"
    )
    assert check_answer(case, record, [], **flags) is not None


def test_two_rebuilds_give_the_same_blocks(clean_db: str, golden_dir: Path) -> None:
    first, texts_a, _ = rebuild(clean_db, golden_dir)
    second, texts_b, _ = rebuild(clean_db, golden_dir)

    def view(contexts: dict[str, Any]) -> dict[str, Any]:
        return {
            case_id: [(c.document_filename, c.chunk_index, c.content) for c in chunks]
            for case_id, chunks in contexts.items()
        }

    assert view(first) == view(second)
    assert texts_a == texts_b


def test_rebuilding_never_reaches_the_model_and_leaves_the_database_as_it_was(
    clean_db: str,
    golden_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*_a: object, **_k: object) -> None:
        raise AssertionError("the generation phase was reached")

    monkeypatch.setattr(rag_module.RAGService, "generate", forbidden)
    before = {t: count(clean_db, t) for t in ("users", "subjects", "documents", "document_chunks")}

    rebuild(clean_db, golden_dir)

    after = {t: count(clean_db, t) for t in before}
    assert after == before


def test_no_connection_other_than_the_database_driver_is_opened(
    clean_db: str,
    golden_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The driver talks to PostgreSQL below Python; any Python-level connection is a provider."""
    seen: list[Any] = []

    def spy(self: socket.socket, address: Any) -> None:
        seen.append(address)
        raise AssertionError(f"a Python-level connection to {address} was opened")

    monkeypatch.setattr(socket.socket, "connect", spy)

    rebuild(clean_db, golden_dir)

    assert seen == []


def test_the_review_code_has_no_provider_in_it() -> None:
    package = Path(__file__).resolve().parents[1] / "evaluation" / "source_review"
    for path in package.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for forbidden in ("genai", "google.", "httpx", "requests", "urllib.request"):
            assert forbidden not in text, f"{path.name} mentions {forbidden}"
        for line in text.splitlines():
            if "GOOGLE_API_KEY" in line:  # the only mention removes the key from the environment
                assert ".pop(" in line, f"{path.name} reads the provider key: {line.strip()}"
