"""Test-only entry point of the end-to-end run (change `main-flow-e2e`, decision D-E1).

`uvicorn tests.e2e_app:factory` replaces one thing, the builder of the language model, and then
calls the production `app_factory()`, so everything else (the refusal of a superuser database role
included) is the real application. It exists only with `APP_ENV=test` and `LLM_BACKEND=fake`, and
no image runs it.

The model quotes the first sentence of the first retrieved block and cites it. It knows nothing
about what a test expects: if retrieval returns another text, or nothing, the answer changes.
"""

from fastapi import FastAPI

import app.api.chat_deps as chat_deps
from app.core.config import Settings, load_settings
from app.main import app_factory

_OPENING = "<CONTEXT>\n"
_CLOSINGS = ("\n---\n", "\n</CONTEXT>")
NO_CONTEXT_ANSWER = "There is no material in the context to quote."


def first_sentence_of_first_block(system_prompt: str) -> str | None:
    """The first sentence of block `[1]`; None when the prompt carries no block."""
    # The instructions mention the delimiter too: the context is what follows its last opening.
    context = system_prompt.rsplit(_OPENING, 1)[-1]
    if not context.startswith("[1] [Source: "):
        return None
    _, _, body = context.partition("\n")
    for closing in _CLOSINGS:
        body = body.split(closing, 1)[0]
    line = next((part.strip() for part in body.splitlines() if part.strip()), "")
    sentence, separator, _ = line.partition(". ")
    return f"{sentence}." if separator else line or None


class ContextQuotingLLM:
    """Deterministic substitute of the model for the end-to-end run."""

    async def generate(self, system_prompt: str, user_messages: list[dict[str, str]]) -> str:
        sentence = first_sentence_of_first_block(system_prompt)
        return NO_CONTEXT_ANSWER if sentence is None else f"{sentence} [1]"


def _build_quoting_llm(settings: Settings) -> ContextQuotingLLM:
    return ContextQuotingLLM()


def factory() -> FastAPI:
    settings = load_settings()
    if settings.app_env != "test" or settings.llm_backend != "fake":
        raise RuntimeError("the end-to-end entry point exists only in the test environment")
    # A module attribute that is not part of the module's public names, hence `setattr`.
    setattr(chat_deps, "build_llm_service", _build_quoting_llm)  # noqa: B010
    return app_factory()
