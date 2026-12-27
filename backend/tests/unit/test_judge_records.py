"""What is kept of each judge request, and of an output that gave no score."""

import asyncio
from typing import Any

import httpx

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.transport import GatedTransport, keep_unusable

HOST = "judge.invalid"


def _run(replies: list[Any]) -> GatedTransport:
    pending = iter(replies)

    def answer(request: httpx.Request) -> httpx.Response:
        reply = next(pending)
        if isinstance(reply, Exception):
            raise reply
        return httpx.Response(reply[0], json=reply[1])

    gate = RequestGate(10, retry_wait_seconds=0.0)
    transport = GatedTransport(gate, HOST, {}, inner=httpx.MockTransport(answer))
    transport.start_metric()

    async def call() -> None:
        async with httpx.AsyncClient(transport=transport, timeout=5.0) as client:
            await client.post(f"https://{HOST}/x", content=b'{"prompt": "secret words"}')

    asyncio.run(call())
    return transport


def _body(finish: str, text: str) -> dict[str, Any]:
    return {
        "candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": finish}],
        "usageMetadata": {
            "promptTokenCount": 7,
            "candidatesTokenCount": 4096,
            "thoughtsTokenCount": 3,
        },
    }


def test_each_attempt_has_its_time_outcome_and_tokens() -> None:
    transport = _run([httpx.ReadTimeout("x"), (200, _body("STOP", "ok"))])

    lost, answered = transport.log

    assert (lost["attempt"], lost["error"]) == (1, "ReadTimeout")
    assert (answered["attempt"], answered["status"], answered["finish_reason"]) == (2, 200, "STOP")
    assert answered["tokens"] == {"input": 7, "output": 4096, "reasoning": 3}
    for entry in transport.log:
        assert entry["duration_ms"] >= 0 and entry["started_at"].endswith("+00:00")
    assert "secret words" not in str(transport.log)


def test_an_unusable_output_is_kept_cut_at_the_limit() -> None:
    transport = _run([(200, _body("MAX_TOKENS", "x" * 30_000))])
    entry: dict[str, Any] = {}

    keep_unusable(entry, "unusable", transport)

    (kept,) = entry["provider_output"]
    assert len(kept["body"]) == 20_000 and kept["cut"]
    assert "MAX_TOKENS" in kept["body"] or transport.log[0]["finish_reason"] == "MAX_TOKENS"


def test_a_usable_score_keeps_no_response() -> None:
    transport = _run([(200, _body("STOP", "fine"))])
    entry: dict[str, Any] = {}

    keep_unusable(entry, "scored", transport)

    assert entry == {}


def test_the_next_metric_does_not_inherit_the_output() -> None:
    transport = _run([(200, _body("STOP", "earlier"))])
    transport.start_metric()
    entry: dict[str, Any] = {}

    keep_unusable(entry, "unusable", transport)

    assert entry["provider_output"] == [] and transport.log == []
