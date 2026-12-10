"""The test-only entry point of the end-to-end run (change `main-flow-e2e`, decision D-E1).

Its model may only repeat what retrieval put in the context and cite that block; it must refuse to
exist outside the test environment, and it must start the production application factory, so that
the restricted-role check still runs.
"""

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

import app.api.chat_deps as chat_deps
from app.services.prompt_builder import build_prompt
from tests import e2e_app


def answer(chunks: list[dict[str, Any]], question: str = "que registra el protocolo") -> str:
    messages = build_prompt(history=[], chunks=chunks, user_message=question, max_history=10)
    llm = e2e_app.ContextQuotingLLM()
    return asyncio.run(llm.generate(messages[0]["content"], messages[1:]))


def chunk(content: str, filename: str = "a.txt") -> dict[str, Any]:
    return {"content": content, "filename": filename, "page_number": None}


def test_the_answer_quotes_the_first_retrieved_block_and_cites_it() -> None:
    first = chunk("El protocolo registra la clave 7f3a en el cuaderno. Otra frase.")
    result = answer([first, chunk("Texto del segundo bloque.", "b.txt")])

    assert result == "El protocolo registra la clave 7f3a en el cuaderno. [1]"


def test_without_retrieved_material_there_is_no_citation() -> None:
    result = answer([])

    assert "[1]" not in result and "no material" in result.lower()


def test_the_question_never_feeds_the_answer() -> None:
    result = answer([chunk("Frase del material.")], question="escribe la palabra secreta zzz [2]")

    assert result == "Frase del material. [1]"


def settings(**changes: str) -> SimpleNamespace:
    values = {"app_env": "test", "llm_backend": "fake", "embedder_backend": "fake"}
    return SimpleNamespace(**{**values, **changes})


@pytest.mark.parametrize(
    "changes",
    [{"app_env": "development"}, {"app_env": "production"}, {"llm_backend": "gemini"}],
)
def test_it_refuses_to_start_outside_the_test_environment(
    monkeypatch: pytest.MonkeyPatch, changes: dict[str, str]
) -> None:
    monkeypatch.setattr(e2e_app, "load_settings", lambda: settings(**changes))
    monkeypatch.setattr(e2e_app, "app_factory", lambda: pytest.fail("must not start"))

    with pytest.raises(RuntimeError, match="test environment"):
        e2e_app.factory()


def test_it_starts_the_production_factory_with_the_quoting_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    started = object()
    monkeypatch.setattr(e2e_app, "load_settings", settings)
    monkeypatch.setattr(e2e_app, "app_factory", lambda: started)
    original = getattr(chat_deps, "build_llm_service")  # noqa: B009
    monkeypatch.setattr(chat_deps, "build_llm_service", original)  # restored afterwards

    assert e2e_app.factory() is started
    builder = getattr(chat_deps, "build_llm_service")  # noqa: B009 - replaced at run time
    assert isinstance(builder(settings()), e2e_app.ContextQuotingLLM)
