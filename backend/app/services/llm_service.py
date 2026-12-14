"""LLM service: protocol, Gemini wrapper and fake for tests (design D1).

The ``LLMService`` protocol isolates the rest of the codebase from the LangChain API surface.
Only this module imports ``langchain-google-genai``.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

from app.core.errors import LLMBlockedError, LLMUnavailableError
from app.services.llm_usage import CallReport
from app.services.practice_rules import PRACTICE_PROMPT_MARK

if TYPE_CHECKING:
    from app.core.config import Settings

logger = logging.getLogger(__name__)


# --- protocol ----------------------------------------------------------------------------------


@runtime_checkable
class LLMService(Protocol):
    async def generate(
        self,
        system_prompt: str,
        user_messages: list[dict[str, str]],
        *,
        response_schema: dict[str, Any] | None = None,
    ) -> str:
        """The answer as text. With `response_schema` the provider is asked for JSON of that
        shape; the text is still untrusted."""
        ...


# --- fake ---------------------------------------------------------------------------------------


def _fake_questions(request: str) -> str:
    """Deterministic practice questions, as many as the request asks for."""
    count = int("".join(ch for ch in request if ch.isdigit()) or "1")
    return json.dumps(
        [
            {
                "question": f"Fictitious question {number}?",
                "options": ["Right answer", "Wrong A", "Wrong B", "Wrong C"],
                "correct": 0,
                "explanation": "Fictitious explanation from the fake model.",
                "sources": [1],
            }
            for number in range(1, count + 1)
        ]
    )


class FakeLLMService:
    """Deterministic LLM for tests: the answer includes a hash of the last user message."""

    async def generate(
        self,
        system_prompt: str,
        user_messages: list[dict[str, str]],
        *,
        response_schema: dict[str, Any] | None = None,
    ) -> str:
        last = user_messages[-1]["content"] if user_messages else ""
        if system_prompt.startswith(PRACTICE_PROMPT_MARK):
            return _fake_questions(last)
        digest = hashlib.md5(last.encode()).hexdigest()[:8]  # noqa: S324
        return f"[FakeLLM:{digest}] Based on the provided context, here is the answer to: {last}"


def _answer_text(content: object) -> str:
    """Return the text of a provider message: a string, or the text of its content blocks.

    Blocks that carry no text (images, tool calls) are ignored. An answer with no text at all
    comes back as an empty string, which the caller treats as a blocked answer.
    """
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""
    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            text = block.get("text")
            if isinstance(text, str):
                parts.append(text)
    return "".join(parts).strip()


# --- Gemini (langchain-google-genai) -----------------------------------------------------------


class GeminiLLMService:
    """Wraps ``ChatGoogleGenerativeAI`` behind the ``LLMService`` protocol."""

    def __init__(self, model: Any, timeout_seconds: int, report: CallReport | None = None) -> None:
        self._model = model
        self._timeout = timeout_seconds
        # Change `llm-usage-metering`: filled during the call when metering is on, else None.
        self.report = report

    async def generate(
        self,
        system_prompt: str,
        user_messages: list[dict[str, str]],
        *,
        response_schema: dict[str, Any] | None = None,
    ) -> str:
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

        messages: list[SystemMessage | HumanMessage | AIMessage] = [
            SystemMessage(content=system_prompt),
        ]
        for msg in user_messages:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))

        options: dict[str, Any] = {}
        if response_schema is not None:
            options = {
                "response_mime_type": "application/json",
                "response_schema": response_schema,
            }
        try:
            # The client's timeout is per attempt: this one bounds the whole wait, retries included.
            response = await asyncio.wait_for(
                self._model.ainvoke(messages, **options), self._timeout
            )
        except TimeoutError:
            self._note("timeout")
            logger.warning("llm timeout")
            raise LLMUnavailableError() from None
        except Exception as exc:
            self._note_failure(exc)
            if _is_safety_block(exc):
                logger.warning("llm safety block")
                raise LLMBlockedError() from None
            if _is_rate_limit_or_server_error(exc):
                logger.warning("llm provider error")
                raise LLMUnavailableError() from None
            logger.warning("llm unexpected error")
            raise LLMUnavailableError() from None

        if self.report is not None:
            self.report.observe(response)
        if _is_blocked_response(response):
            self._note("blocked")
            logger.warning("llm safety block")
            raise LLMBlockedError()
        text = _answer_text(response.content)
        if not text:
            self._note("empty")
            logger.warning("llm empty answer")
            raise LLMBlockedError()
        self._note("success")
        return text

    def _note(self, outcome: str) -> None:
        if self.report is not None:
            self.report.outcome = outcome

    def _note_failure(self, exc: BaseException) -> None:
        """The outcome of a failed call; how the chat classifies the error does not change."""
        if self.report is None:
            return
        code = _status_code(exc)
        self.report.http_status = code if code is not None and 100 <= code <= 599 else None
        if _is_safety_block(exc):
            self.report.outcome = "blocked"
        elif "Timeout" in type(exc).__name__:
            self.report.outcome = "timeout"
        else:
            self.report.outcome = "provider_error"


def _is_rate_limit_or_server_error(exc: BaseException) -> bool:
    try:
        from google.genai.errors import ClientError, ServerError

        if isinstance(exc, (ClientError, ServerError)):
            return True
    except ImportError:
        pass
    cls_name = type(exc).__name__
    return "ServerError" in cls_name or "ClientError" in cls_name


_REFUSAL_FINISH_REASONS = frozenset({"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST"})
_NO_BLOCK_REASONS = frozenset({"", "0", "BLOCK_REASON_UNSPECIFIED"})


def _is_blocked_response(response: object) -> bool:
    """A refusal reported by the provider in the response metadata (structured signals only)."""
    metadata = getattr(response, "response_metadata", None)
    if not isinstance(metadata, dict):
        return False
    if str(metadata.get("finish_reason", "")).upper() in _REFUSAL_FINISH_REASONS:
        return True
    feedback = metadata.get("prompt_feedback")
    if not isinstance(feedback, dict):
        return False
    reason = feedback.get("block_reason")
    reason = getattr(reason, "name", reason)
    if isinstance(reason, bool):
        return False
    if isinstance(reason, int):
        return reason != 0
    return isinstance(reason, str) and reason.strip().upper() not in _NO_BLOCK_REASONS


def _status_code(exc: BaseException) -> int | None:
    """Status code of the error or, for a wrapped one, of its cause (the chain is bounded)."""
    current: BaseException | None = exc
    for _ in range(5):
        if current is None:
            return None
        code = getattr(current, "code", None)
        if isinstance(code, int) and not isinstance(code, bool):
            return code
        current = current.__cause__
    return None


def _is_safety_block(exc: BaseException) -> bool:
    """A provider error that names a safety block.

    The status code decides first: 429 and 5xx are never a block, whatever their text says. The
    langchain wrapper of a rate-limit error has no status of its own, so the cause is read too.
    The text counts only for an exception of the Google client libraries, with no status or 400.
    """
    code = _status_code(exc)
    if code is not None and code != 400:
        return False
    if not type(exc).__module__.startswith(("google.", "langchain_google_genai")):
        return False
    msg = str(exc).lower()
    return "safety" in msg or "blocked" in msg


# --- factory ------------------------------------------------------------------------------------


def build_llm_service(settings: Settings) -> LLMService:
    """Build the configured LLM service (same pattern as ``build_embedder``)."""
    if settings.llm_backend == "fake":
        return FakeLLMService()

    from langchain_google_genai import ChatGoogleGenerativeAI

    if settings.google_api_key is None:  # pragma: no cover – guarded by the validator
        msg = "GOOGLE_API_KEY is required"
        raise ValueError(msg)
    report: CallReport | None = None
    options: dict[str, Any] = {}
    if getattr(settings, "llm_usage_metering_enabled", False) is True:
        # A request hook that only counts: it does not change the retries. The library
        # also hands it to its synchronous client, where it would not count: only `ainvoke` is
        # used here.
        report = CallReport()
        options["client_args"] = {"event_hooks": {"request": [report.count_request]}}
    model = ChatGoogleGenerativeAI(
        model=settings.chat_llm_model,
        google_api_key=settings.google_api_key.get_secret_value(),
        timeout=settings.chat_llm_timeout_seconds,
        # Total requests per question, not retries: 1 means no retry (TD-096).
        max_retries=settings.chat_llm_max_attempts,
        **options,
    )
    return GeminiLLMService(
        model=model, timeout_seconds=settings.chat_llm_timeout_seconds, report=report
    )
