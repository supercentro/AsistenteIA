"""Rebuilding the retrieved blocks of the stored answers offline, and checking the result.

The answer files keep the ranks and the files of the cited blocks, not their text. The text is
rebuilt with the same code the harness used (`build_fixture` and `prepare_case` of `runner.py`)
against a disposable database, with the local embedder and a model that fails if it is ever called.
"""

import sys
from collections.abc import Sequence
from typing import Any

from sqlalchemy import Engine

from app.core.config import Settings
from app.core.database import create_db_engine, create_session_factory
from app.rag.embedder import Embedder
from app.repositories.chunk_repository import ScoredChunk
from tests.evaluation.attribution import classify_answer
from tests.evaluation.cases import Case, GoldenSet
from tests.evaluation.runner import (  # noqa: PLC2701 - the cleanup of exactly what was created
    Fixture,
    _cleanup,
    _Created,
    build_fixture,
    prepare_case,
)


class _NoModel:
    """The language model of the rebuilding path: any call is a bug and stops the tool."""

    async def generate(
        self,
        system_prompt: str,
        user_messages: list[dict[str, str]],
        *,
        response_schema: dict[str, Any] | None = None,
    ) -> str:
        raise AssertionError("the review never calls a language model")


def rebuild_contexts(
    url: str, settings: Settings, golden: GoldenSet, embedder: Embedder
) -> tuple[dict[str, list[ScoredChunk]], dict[str, list[str]], Fixture | None]:
    """Chunks retrieved for each case with the production settings, and the text of every chunk.

    Cases that retrieve nothing, or are denied, map to an empty list. Everything the rebuild
    created is removed before returning.
    """
    created = _Created()
    engine: Engine = create_db_engine(url)
    try:
        factory = create_session_factory(engine)
        fixture = build_fixture(url, golden, embedder, (), created, factory)
        contexts: dict[str, list[ScoredChunk]] = {}
        for case in golden.cases:
            context = prepare_case(fixture, case, settings, embedder, _NoModel())
            contexts[case.id] = list(context.chunks) if context is not None else []
        return contexts, fixture.chunk_texts, fixture
    finally:
        engine.dispose()
        for message in _cleanup(url, created):
            print(message, file=sys.stderr)


def check_answer(
    case: Case,
    record: dict[str, Any],
    chunks: Sequence[ScoredChunk],
    *,
    unsupported_stored: bool,
    stale_stored: bool,
    fallback_stored: bool,
) -> str | None:
    """None when the rebuilt blocks reproduce the stored classification of the answer.

    Files and ranks alone could be permuted inside one file, so the whole classification of the
    production selection is recomputed and compared: markers, cited ranks, cited files, fallback,
    and the unsupported and stale flags the run stored.
    """
    if max([*record["cited_ranks"], 0]) > len(chunks):
        return "the rebuilt retrieval has fewer blocks than the answer cited"
    result = classify_answer(case, record["answer"], chunks)
    if list(result.markers) != list(record["markers"]):
        return "the markers differ"
    if list(result.cited) != list(record["cited_ranks"]):
        return "the cited ranks differ"
    if [chunks[rank - 1].document_filename for rank in result.cited] != list(record["cited_files"]):
        return "the cited files differ"
    if result.fallback != bool(record["fallback"]):
        return "the fallback flag differs"
    if bool(result.unsupported) != unsupported_stored:
        return "the unsupported flag differs"
    if bool(result.stale_markers) != stale_stored:
        return "the stale-marker flag differs"
    if (result.fallback and result.supporting is not None) != fallback_stored:
        return "the fallback membership differs"
    return None
