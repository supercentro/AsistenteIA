"""The shared door of every engine: one host, a timeout, counted and retried by the gate."""

import asyncio

import httpx
import pytest

from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.transport import GatedTransport

HOST = "judge.invalid"


def send(
    statuses: list[int], host: str = HOST, timeout: float | None = 5.0
) -> tuple[RequestGate, GatedTransport, dict[str, int]]:
    replies = iter(statuses)
    body = {"candidates": [{"finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": 7}}
    inner = httpx.MockTransport(lambda request: httpx.Response(next(replies), json=body))
    gate, tokens = RequestGate(10, retry_wait_seconds=0.0), dict[str, int]()
    transport = GatedTransport(gate, HOST, tokens, inner=inner)

    async def call() -> None:
        async with httpx.AsyncClient(transport=transport, timeout=timeout) as client:
            await client.post(f"https://{host}/x")

    asyncio.run(call())
    return gate, transport, tokens


def test_a_request_is_counted_with_its_tokens() -> None:
    gate, transport, tokens = send([200])
    assert gate.requests == 1 and tokens == {"input": 7}
    (entry,) = transport.log
    assert (entry["status"], entry["finish_reason"]) == (200, "STOP")


def test_a_transient_failure_is_sent_once_more_by_the_gate() -> None:
    gate, transport, _ = send([503, 200])
    assert gate.requests == 2 and len(transport.log) == 2


@pytest.mark.parametrize(("host", "timeout"), [("other.invalid", 5.0), (HOST, None)])
def test_another_host_or_no_timeout_is_refused(host: str, timeout: float | None) -> None:
    with pytest.raises(httpx.ConnectError):
        send([200], host=host, timeout=timeout)
