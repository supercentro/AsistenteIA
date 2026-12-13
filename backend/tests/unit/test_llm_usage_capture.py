"""What is captured from a model call (change `llm-usage-metering`).

The figures come from the provider's response, attempts are counted by a request hook, and nothing
else of the request or the response is kept. The last tests use the installed client against a
local fake server (loopback only, invented key): they fail if the library stops using the hook.
"""

import asyncio
import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from typing import Any

import pytest

from app.core.errors import LLMBlockedError, LLMUnavailableError
from app.services import llm_service
from app.services.llm_usage import CallReport

USAGE = {
    "input_tokens": 120,
    "output_tokens": 37,
    "total_tokens": 157,
    "input_token_details": {"cache_read": 5},
    "output_token_details": {"reasoning": 7},
}


class Model:
    def __init__(self, result: Any) -> None:
        self.result = result

    async def ainvoke(self, messages: Any) -> Any:
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


def response(content: str = "respuesta", **metadata: Any) -> SimpleNamespace:
    return SimpleNamespace(
        content=content,
        usage_metadata=USAGE,
        response_metadata={"model_name": "gemini-x-001", "finish_reason": "STOP", **metadata},
    )


def ask(result: Any) -> tuple[CallReport, str | None]:
    report = CallReport()
    service = llm_service.GeminiLLMService(Model(result), timeout_seconds=5, report=report)
    try:
        return report, asyncio.run(service.generate("sistema", [{"role": "user", "content": "q"}]))
    except (LLMBlockedError, LLMUnavailableError):
        return report, None


def test_a_successful_answer_keeps_the_figures_of_the_provider() -> None:
    report, answer = ask(response())

    assert answer == "respuesta"
    assert report.outcome == "success" and report.model == "gemini-x-001"
    assert (report.input_tokens, report.output_tokens) == (120, 37)
    assert (report.reasoning_tokens, report.cached_tokens) == (7, 5)


@pytest.mark.parametrize(
    ("result", "outcome"),
    [(response(finish_reason="SAFETY"), "blocked"), (response(content="   "), "empty")],
)
def test_a_blocked_or_empty_response_keeps_its_figures(result: Any, outcome: str) -> None:
    report, answer = ask(result)

    assert answer is None and report.outcome == outcome and report.input_tokens == 120


class ReadTimeout(Exception):
    pass


@pytest.mark.parametrize(
    ("error", "outcome"),
    [
        (TimeoutError(), "timeout"),
        (ReadTimeout(), "timeout"),
        (RuntimeError("x"), "provider_error"),
    ],
)
def test_an_error_has_an_outcome_and_no_figure(error: Exception, outcome: str) -> None:
    report, _ = ask(error)

    assert report.outcome == outcome
    assert report.input_tokens is None and report.output_tokens is None


@pytest.mark.parametrize(
    "usage",
    [None, {}, {"input_tokens": -1, "output_tokens": "9"}, {"input_tokens": True}],
)
def test_missing_or_nonsense_figures_stay_unknown(usage: Any) -> None:
    broken = response()
    broken.usage_metadata = usage

    report, _ = ask(broken)

    assert report.input_tokens is None and report.output_tokens is None


@pytest.mark.parametrize("name", ["x" * 200, "modelo <script>", "", 7])
def test_a_strange_model_name_is_not_kept(name: Any) -> None:
    report, _ = ask(response(model_name=name))

    assert report.model is None


def test_attempts_are_unknown_when_nothing_was_counted() -> None:
    assert CallReport().attempts is None


def settings(**changes: Any) -> SimpleNamespace:
    values: dict[str, Any] = {
        "llm_backend": "gemini",
        "chat_llm_model": "gemini-3.1-flash-lite",
        "chat_llm_timeout_seconds": 30,
        "chat_llm_max_attempts": 6,
        "google_api_key": SimpleNamespace(get_secret_value=lambda: "not-a-key"),
        "llm_usage_metering_enabled": False,
    }
    return SimpleNamespace(**{**values, **changes})


def test_with_metering_off_the_client_is_built_as_before(monkeypatch: pytest.MonkeyPatch) -> None:
    import langchain_google_genai

    built: list[dict[str, Any]] = []

    def remember(**kwargs: Any) -> object:
        built.append(kwargs)
        return object()

    monkeypatch.setattr(langchain_google_genai, "ChatGoogleGenerativeAI", remember)

    service = llm_service.build_llm_service(settings())  # type: ignore[arg-type]

    assert set(built[0]) == {"model", "google_api_key", "timeout", "max_retries"}
    assert getattr(service, "report", None) is None


@contextmanager
def fake_provider(codes: list[int]) -> Iterator[tuple[str, list[int]]]:
    seen: list[int] = []
    body = {
        "candidates": [
            {"content": {"parts": [{"text": "ok"}], "role": "model"}, "finishReason": "STOP"}
        ],
        "usageMetadata": {
            "promptTokenCount": 11,
            "candidatesTokenCount": 3,
            "totalTokenCount": 14,
        },
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def do_POST(self) -> None:  # noqa: N802
            self.rfile.read(int(self.headers.get("content-length", 0)))
            code = codes.pop(0) if codes else 200
            seen.append(code)
            payload = body if code == 200 else {"error": {"code": code, "message": "x"}}
            data = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", seen
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize(("codes", "attempts"), [([], 1), ([503, 503], 3)])
def test_the_installed_client_is_counted_attempt_by_attempt(
    monkeypatch: pytest.MonkeyPatch, codes: list[int], attempts: int
) -> None:
    import langchain_google_genai

    real = langchain_google_genai.ChatGoogleGenerativeAI
    with fake_provider(list(codes)) as (url, seen):
        monkeypatch.setattr(
            langchain_google_genai,
            "ChatGoogleGenerativeAI",
            lambda **kw: real(base_url=url, **kw),
        )
        service = llm_service.build_llm_service(
            settings(llm_usage_metering_enabled=True)  # type: ignore[arg-type]
        )
        answer = asyncio.run(service.generate("s", [{"role": "user", "content": "q"}]))

    report = getattr(service, "report")  # noqa: B009
    assert answer == "ok"
    assert report.attempts == len(seen) == attempts
    assert (report.input_tokens, report.output_tokens) == (11, 3)


def test_the_attempts_of_a_failed_call_are_counted_too(monkeypatch: pytest.MonkeyPatch) -> None:
    import langchain_google_genai

    real = langchain_google_genai.ChatGoogleGenerativeAI
    with fake_provider([400]) as (url, seen):
        monkeypatch.setattr(
            langchain_google_genai,
            "ChatGoogleGenerativeAI",
            lambda **kw: real(base_url=url, **kw),
        )
        service = llm_service.build_llm_service(
            settings(llm_usage_metering_enabled=True)  # type: ignore[arg-type]
        )
        with pytest.raises(LLMUnavailableError):
            asyncio.run(service.generate("s", [{"role": "user", "content": "q"}]))

    report = getattr(service, "report")  # noqa: B009
    assert report.attempts == len(seen) == 1
    assert report.outcome == "provider_error" and report.http_status == 400
