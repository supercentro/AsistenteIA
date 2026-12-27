"""The real model as the harness uses it: one request per call, no hidden retries.

The application builds `ChatGoogleGenerativeAI` with the library's retry policy, so one logical
call can become several real requests. The harness counts the free-tier requests it
makes (the cap counts calls, one attempt each), so it builds the same wrapper with a single
attempt and records the kind of every failure (the class and the HTTP status, never the message).
"""

from collections import Counter
from typing import Any

from app.core.config import Settings
from app.services.llm_service import FakeLLMService, GeminiLLMService, _status_code
from app.services.llm_usage import CallReport


class RecordingModel:
    """Delegates `ainvoke`, counts the requests and the kinds of the errors."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.requests = 0
        self.error_kinds: Counter[str] = Counter()
        self.last_error: BaseException | None = None  # of the last request only
        self.finish_reason: str | None = None

    async def ainvoke(self, messages: Any) -> Any:
        self.requests += 1
        self.last_error = self.finish_reason = None
        try:
            response = await self._inner.ainvoke(messages)
        except BaseException as error:  # a cancelled call is the deadline of the application
            self.last_error = error
            if isinstance(error, Exception):
                self.error_kinds[f"{type(error).__name__}:{_status_code(error)}"] += 1
            raise
        metadata = getattr(response, "response_metadata", None)
        reason = metadata.get("finish_reason") if isinstance(metadata, dict) else None
        self.finish_reason = None if reason is None else str(reason)[:40]
        return response


class HarnessGeminiService(GeminiLLMService):
    """The application's Gemini wrapper plus access to what the recording model saw."""

    def __init__(self, model: RecordingModel, timeout_seconds: int) -> None:
        super().__init__(model=model, timeout_seconds=timeout_seconds)
        self.recorder = model

    @property
    def failure(self) -> BaseException | None:
        """What the provider library raised, before the application wrapped it."""
        return self.recorder.last_error

    @property
    def finish_reason(self) -> str | None:
        return self.recorder.finish_reason

    async def generate(
        self,
        system_prompt: str,
        user_messages: list[dict[str, str]],
        *,
        response_schema: dict[str, Any] | None = None,
    ) -> str:
        # A new report per call: the production wrapper fills it with the provider's usage.
        self.report = CallReport()
        self.recorder.last_error = self.recorder.finish_reason = None
        return await super().generate(system_prompt, user_messages, response_schema=response_schema)


def build_gemini_service(settings: Settings) -> HarnessGeminiService:
    """Gemini behind the application's wrapper, with retries disabled and requests recorded."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    if settings.google_api_key is None:
        raise ValueError("GOOGLE_API_KEY is required")
    model = ChatGoogleGenerativeAI(
        model=settings.chat_llm_model,
        google_api_key=settings.google_api_key.get_secret_value(),
        timeout=settings.chat_llm_timeout_seconds,
        max_retries=1,  # HttpRetryOptions(attempts=1): a single attempt, no hidden retries
    )
    # Above the client timeout on purpose: the application deadline must not cancel the call before
    # the client reports its own error, which the harness records by kind.
    deadline = settings.chat_llm_timeout_seconds + 5
    return HarnessGeminiService(RecordingModel(model), deadline)


class CutLLMService(FakeLLMService):
    """The fake model, then a provider that stops answering: how a cut run is rehearsed."""

    def __init__(self, answered: int) -> None:
        super().__init__()
        self._left = answered

    async def generate(self, *args: Any, **kwargs: Any) -> str:
        if self._left <= 0:
            raise TimeoutError("simulated provider cut")
        self._left -= 1
        return await super().generate(*args, **kwargs)


class FlakyLLMService(FakeLLMService):
    """The fake model failing some calls, by number: how a passing failure is rehearsed."""

    def __init__(self, failing: frozenset[int]) -> None:
        super().__init__()
        self._failing = failing
        self._made = 0

    async def generate(self, *args: Any, **kwargs: Any) -> str:
        self._made += 1
        if self._made in self._failing:
            raise TimeoutError("simulated passing failure")
        return await super().generate(*args, **kwargs)
