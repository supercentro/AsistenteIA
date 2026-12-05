"""The evaluation harness with a forced explanation preference (change `student-learning-profile`).

With the fake model this proves mechanics only: the preference reaches the production read phase of
every turn, and retrieval and attribution are exactly the ones of a run with nothing stored. It says
nothing about how a real model behaves (decision Q8, design P10).
"""

from pathlib import Path
from typing import Any

import pytest

from app.rag.embedder import FakeEmbedder
from app.services import rag_service as rag_module
from app.services.llm_service import FakeLLMService
from tests.evaluation.__main__ import _forced
from tests.evaluation.cases import golden_set_digest, load_golden_set
from tests.evaluation.guards import HarnessRefusedError
from tests.evaluation.runner import RunSettings, run_evaluation
from tests.integration.helpers import build_settings
from tests.integration.test_evaluation_harness import golden_dir
from tests.sql_support import count

__all__ = ["golden_dir"]  # fixture of the harness tests

OPTIONS: dict[str, Any] = {
    "mode": "answers",
    "top_ks": [3, 5],
    "thresholds": [0.1, 0.3],
    "default_top_k": 5,
    "default_threshold": 0.1,
    "max_calls": 10,
    "revision": "test",
    "embedder_name": "fake",
    "model_name": "fake",
}


def run(url: str, golden: Path, forced: tuple[tuple[str, str], ...]) -> Any:
    settings = build_settings(
        url,
        chat_top_k=5,
        chat_relevance_threshold=0.1,
        student_preferences_enabled=bool(forced),
    )
    return run_evaluation(
        url,
        settings,
        load_golden_set(golden),
        FakeEmbedder(),
        FakeLLMService(),
        RunSettings(**OPTIONS, forced_preference=forced),
    )


def test_a_forced_preference_reaches_every_turn_and_changes_no_retrieval_or_attribution(
    clean_db: str, golden_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    baseline = run(clean_db, golden_dir, ())
    seen: list[tuple[str | None, str | None]] = []
    original = rag_module.RAGService.generate

    async def spy(self: Any, context: Any) -> str:
        seen.append((context.answer_length, context.explanation_style))
        return await original(self, context)

    monkeypatch.setattr(rag_module.RAGService, "generate", spy)

    forced = run(
        clean_db, golden_dir, (("answer_length", "brief"), ("explanation_style", "with_examples"))
    )

    assert seen and set(seen) == {("brief", "with_examples")}
    assert forced.rows == baseline.rows
    assert forced.attribution == baseline.attribution
    assert forced.problems == baseline.problems == []
    assert count(clean_db, "student_subject_preferences") == 0  # removed with the synthetic users


def test_the_report_names_the_stored_option_and_the_digest_of_the_golden_set(
    clean_db: str, golden_dir: Path
) -> None:
    forced = run(clean_db, golden_dir, (("explanation_style", "step_by_step"),))
    plain = run(clean_db, golden_dir, ())

    assert forced.header.preference == "explanation_style=step_by_step"
    assert plain.header.preference == "none"
    assert forced.header.golden_set_digest == golden_set_digest(golden_dir)
    assert len(forced.header.golden_set_digest) == 64


def test_a_run_with_nothing_stored_sends_no_preference(
    clean_db: str, golden_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[str | None, str | None]] = []
    original = rag_module.RAGService.generate

    async def spy(self: Any, context: Any) -> str:
        seen.append((context.answer_length, context.explanation_style))
        return await original(self, context)

    monkeypatch.setattr(rag_module.RAGService, "generate", spy)

    run(clean_db, golden_dir, ())

    assert seen and set(seen) == {(None, None)}


@pytest.mark.parametrize(
    "raw",
    [
        "answer_length=very_long",
        "color=blue",
        "answer_length",
        "explanation_style=BRIEF",
        "answer_length=brief,answer_length=detailed",
    ],
)
def test_the_option_refuses_anything_outside_the_closed_choices(raw: str) -> None:
    with pytest.raises(HarnessRefusedError):
        _forced(raw)


def test_the_option_accepts_the_closed_choices() -> None:
    assert _forced("answer_length=brief,explanation_style=step_by_step") == (
        ("answer_length", "brief"),
        ("explanation_style", "step_by_step"),
    )
    assert _forced(None) == ()
