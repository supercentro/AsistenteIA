"""The HTTP door of every scoring engine: one host, a timeout, counted and retried by the gate."""

import time
from datetime import UTC, datetime
from typing import Any

import httpx

from tests.evaluation.judge.gate import RequestGate

PROVIDER_HOST = "generativelanguage.googleapis.com"
_TOKENS = {
    "promptTokenCount": "input",
    "candidatesTokenCount": "output",
    "thoughtsTokenCount": "reasoning",
}
# Of an output that gave no score, how much of what the provider returned is kept.
KEPT_CHARS = 20_000


class GatedTransport(httpx.AsyncBaseTransport):
    def __init__(
        self,
        gate: RequestGate,
        host: str,
        tokens: dict[str, int],
        *,
        inner: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._inner = inner or httpx.AsyncHTTPTransport()
        self._gate = gate
        self._host = host
        self._tokens = tokens
        self.log: list[dict[str, Any]] = []  # one entry per request sent, of the current metric
        self.returned: list[str] = []  # the successful bodies of the current metric

    def start_metric(self) -> None:
        self.log, self.returned = [], []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.host != self._host:
            raise httpx.ConnectError("a request to a host that is not the judge was refused")
        if request.extensions.get("timeout", {}).get("read") is None:
            raise httpx.ConnectError("a request without a timeout was refused")
        sent = 0

        async def attempt() -> httpx.Response:
            nonlocal sent
            sent += 1
            return await self._attempt(request, sent)

        return await self._gate.call(attempt, status=lambda response: response.status_code)

    async def _attempt(self, request: httpx.Request, number: int) -> httpx.Response:
        """One HTTP request and its trace entry; the gate decides whether there is another."""
        entry: dict[str, Any] = {"attempt": number, "started_at": datetime.now(UTC).isoformat()}
        started = time.perf_counter()
        try:
            response = await self._inner.handle_async_request(request)
            await response.aread()
        except Exception as error:
            entry["duration_ms"] = round((time.perf_counter() - started) * 1000, 1)
            self.log.append(entry | {"error": type(error).__name__})
            raise
        entry["duration_ms"] = round((time.perf_counter() - started) * 1000, 1)
        entry["status"] = response.status_code
        if response.status_code < 400:
            entry["tokens"] = self._count(response)
            self.returned.append(response.text)
            try:
                entry["finish_reason"] = response.json()["candidates"][0]["finishReason"]
            except (ValueError, KeyError, IndexError, TypeError):
                entry["error"] = response.text[:300]
        else:
            entry["error"] = response.text[:300]
        self.log.append(entry)
        return response

    def _count(self, response: httpx.Response) -> dict[str, int]:
        """The tokens of one response, added to the total of the run."""
        try:
            usage = response.json().get("usageMetadata", {})
        except ValueError:
            return {}
        found = {
            label: usage[name]
            for name, label in _TOKENS.items()
            if isinstance(usage.get(name), int)
        }
        for label, figure in found.items():
            self._tokens[label] = self._tokens.get(label, 0) + figure
        return found


def keep_unusable(entry: dict[str, Any], outcome: str, transport: GatedTransport) -> None:
    """What the provider returned for a metric that gave no score, cut; nothing otherwise."""
    if outcome == "unusable":
        entry["provider_output"] = [
            {"body": body[:KEPT_CHARS], "cut": len(body) > KEPT_CHARS}
            for body in transport.returned
        ]
