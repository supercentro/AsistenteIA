"""The HTTP door of every scoring engine: one host, a timeout, counted and retried by the gate."""

from typing import Any

import httpx

from tests.evaluation.judge.gate import RequestGate

PROVIDER_HOST = "generativelanguage.googleapis.com"
_TOKENS = {
    "promptTokenCount": "input",
    "candidatesTokenCount": "output",
    "thoughtsTokenCount": "reasoning",
}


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

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.host != self._host:
            raise httpx.ConnectError("a request to a host that is not the judge was refused")
        if request.extensions.get("timeout", {}).get("read") is None:
            raise httpx.ConnectError("a request without a timeout was refused")
        return await self._gate.call(
            lambda: self._attempt(request), status=lambda response: response.status_code
        )

    async def _attempt(self, request: httpx.Request) -> httpx.Response:
        """One HTTP request and its trace entry; the gate decides whether there is another."""
        try:
            response = await self._inner.handle_async_request(request)
            await response.aread()
        except Exception as error:
            self.log.append({"error": type(error).__name__})
            raise
        entry: dict[str, Any] = {"status": response.status_code}
        if response.status_code < 400:
            self._count(response)
            try:
                entry["finish_reason"] = response.json()["candidates"][0]["finishReason"]
            except (ValueError, KeyError, IndexError, TypeError):
                entry["error"] = response.text[:300]
        else:
            entry["error"] = response.text[:300]
        self.log.append(entry)
        return response

    def _count(self, response: httpx.Response) -> None:
        try:
            usage = response.json().get("usageMetadata", {})
        except ValueError:
            return
        for name, label in _TOKENS.items():
            if isinstance(usage.get(name), int):
                self._tokens[label] = self._tokens.get(label, 0) + usage[name]
