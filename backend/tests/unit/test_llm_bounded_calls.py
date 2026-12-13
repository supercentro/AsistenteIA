"""A failing provider costs a bounded wait and a bounded number of requests (TD-096).

The installed client talks to a local fake server: loopback only, invented key, no real call.
"""

import asyncio
import json
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import LLMUnavailableError
from app.services import llm_service

_OK: dict[str, Any] = {
    "candidates": [
        {"content": {"parts": [{"text": "ok"}], "role": "model"}, "finishReason": "STOP"}
    ]
}
_QUESTION = [{"role": "user", "content": "q"}]


@contextmanager
def _provider(codes: list[int], *, always: int = 200, delay: float = 0.0) -> Iterator[Any]:
    seen: list[int] = []
    release = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def do_POST(self) -> None:  # noqa: N802
            self.rfile.read(int(self.headers.get("content-length", 0)))
            code = codes.pop(0) if codes else always
            seen.append(code)
            release.wait(delay)
            body = _OK if code == 200 else {"error": {"code": code, "message": "x"}}
            data = json.dumps(body).encode()
            try:
                self.send_response(code)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield SimpleNamespace(url=f"http://127.0.0.1:{server.server_port}", seen=seen)
    finally:
        release.set()
        server.shutdown()
        server.server_close()


def _service(monkeypatch: pytest.MonkeyPatch, url: str, **changes: Any) -> Any:
    import langchain_google_genai

    real = langchain_google_genai.ChatGoogleGenerativeAI
    monkeypatch.setattr(
        langchain_google_genai,
        "ChatGoogleGenerativeAI",
        lambda **kw: real(base_url=url, **kw),
    )
    values: dict[str, Any] = {
        "llm_backend": "gemini",
        "chat_llm_model": "gemini-3.1-flash-lite",
        "chat_llm_timeout_seconds": 30,
        "chat_llm_max_attempts": 2,
        "google_api_key": SimpleNamespace(get_secret_value=lambda: "not-a-key"),
        "llm_usage_metering_enabled": True,
    }
    return llm_service.build_llm_service(
        SimpleNamespace(**{**values, **changes})  # type: ignore[arg-type]
    )


def test_a_persistent_rate_limit_stops_after_two_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with _provider([], always=429) as provider:
        service = _service(monkeypatch, provider.url)
        with pytest.raises(LLMUnavailableError):
            asyncio.run(service.generate("s", _QUESTION))

    assert provider.seen == [429, 429]
    assert service.report.attempts == 2


def test_an_isolated_server_error_is_still_recovered(monkeypatch: pytest.MonkeyPatch) -> None:
    with _provider([503]) as provider:
        answer = asyncio.run(_service(monkeypatch, provider.url).generate("s", _QUESTION))

    assert answer == "ok"
    assert provider.seen == [503, 200]


def test_one_attempt_means_no_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    with _provider([503]) as provider:
        service = _service(monkeypatch, provider.url, chat_llm_max_attempts=1)
        with pytest.raises(LLMUnavailableError):
            asyncio.run(service.generate("s", _QUESTION))

    assert provider.seen == [503]


def test_the_timeout_bounds_the_whole_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    # A silent provider: the client's own timeout applies to each attempt, so only a deadline over
    # the whole call ends the wait in time.
    with _provider([503], delay=20.0) as provider:
        service = _service(monkeypatch, provider.url, chat_llm_timeout_seconds=30)
        service._timeout = 0.5  # the setting's minimum is 5 s: shortened for the test
        started = time.monotonic()
        with pytest.raises(LLMUnavailableError):
            asyncio.run(service.generate("s", _QUESTION))
        elapsed = time.monotonic() - started

    assert elapsed < 5
    assert service.report.outcome == "timeout"


@pytest.mark.parametrize("value", ["0", "7", "two"])
def test_an_invalid_number_of_attempts_is_refused(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("CHAT_LLM_MAX_ATTEMPTS", value)

    with pytest.raises(ValidationError, match="chat_llm_max_attempts"):
        Settings()


def test_the_default_number_of_attempts_is_two() -> None:
    assert Settings.model_fields["chat_llm_max_attempts"].default == 2
