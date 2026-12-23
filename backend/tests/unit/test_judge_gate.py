import asyncio

import pytest

from tests.evaluation.judge.gate import GateClosedError, RequestGate


def make(cap: int, pause: float = 0.0) -> tuple[RequestGate, list[float]]:
    slept: list[float] = []

    async def sleep(seconds: float) -> None:
        slept.append(seconds)

    return RequestGate(cap, pause_seconds=pause, sleep=sleep), slept


def admit(gate: RequestGate, times: int) -> None:
    async def run() -> None:
        for _ in range(times):
            await gate.admit()

    asyncio.run(run())


def test_the_request_over_the_cap_is_not_admitted() -> None:
    gate, _ = make(2)
    admit(gate, 2)
    with pytest.raises(GateClosedError):
        admit(gate, 1)
    assert gate.requests == 2
    assert gate.closed == "cap of 2 requests reached"


def test_three_failed_calls_in_a_row_close_the_gate() -> None:
    gate, _ = make(10)
    admit(gate, 3)
    for ok in (False, False, True, False, False):
        gate.record(ok=ok)
    assert gate.closed is None
    gate.record(ok=False)
    assert gate.closed == "stopped after 3 failed calls in a row"
    with pytest.raises(GateClosedError):
        admit(gate, 1)


def test_requests_after_the_first_are_spaced() -> None:
    gate, slept = make(3, pause=6.0)
    admit(gate, 3)
    assert slept == [6.0, 6.0]


def test_a_negative_cap_is_refused() -> None:
    with pytest.raises(ValueError):
        RequestGate(-1)


def test_four_metrics_in_a_row_without_a_result_close_the_gate_but_fewer_do_not() -> None:
    gate = RequestGate(100)
    for ok in (False, False, False, True, False, False, False):
        gate.judged(ok=ok)
    assert gate.closed is None
    gate.judged(ok=False)
    assert gate.closed is not None and "usable" in gate.closed
    assert not gate.interrupted


def test_the_cap_and_failed_requests_are_interruptions() -> None:
    gate = RequestGate(100)
    for _ in range(3):
        gate.record(ok=False)
    assert gate.interrupted


def send(gate: RequestGate, *outcomes: int | Exception) -> tuple[list[int], int | str]:
    """One call whose attempts answer the given statuses or raise, in order."""
    waiting = list(outcomes)
    sent: list[int] = []

    async def attempt() -> int:
        sent.append(len(sent))
        outcome = waiting.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def run() -> int | str:
        try:
            return await gate.call(attempt, status=lambda code: code)
        except OSError as error:
            return type(error).__name__

    result = asyncio.run(run())
    return sent, result


@pytest.mark.parametrize("first", [429, 500, 502, 503, 504, OSError()])
def test_a_transient_failure_is_retried_once_after_a_wait_and_counted(
    first: int | Exception,
) -> None:
    gate, slept = make(10)
    sent, result = send(gate, first, 200)
    assert (len(sent), result, gate.requests, slept) == (2, 200, 2, [30.0])
    assert gate.failed_calls == 0


@pytest.mark.parametrize(
    ("second", "result"), [(503, 503), (OSError(), "OSError")], ids=["status", "raised"]
)
def test_a_call_that_fails_twice_counts_as_one_failed_call(
    second: int | Exception, result: int | str
) -> None:
    gate, _ = make(10)
    assert send(gate, 503, second)[1] == result
    assert (gate.requests, gate.failed_calls, gate.closed) == (2, 1, None)


@pytest.mark.parametrize("code", [400, 401, 403, 404])
def test_other_errors_are_not_retried_and_are_not_the_providers_fault(code: int) -> None:
    gate, slept = make(10)
    sent, result = send(gate, code)
    assert (len(sent), result, slept, gate.failed_calls) == (1, code, [], 0)


def test_there_is_no_retry_without_room_under_the_cap() -> None:
    gate, slept = make(1)
    sent, result = send(gate, 503)
    assert (len(sent), result, slept, gate.failed_calls) == (1, 503, [], 1)


def test_an_outage_costs_at_most_six_requests() -> None:
    gate, _ = make(100)
    for _ in range(3):
        send(gate, 503, 503)
    with pytest.raises(GateClosedError):
        send(gate, 200)
    assert gate.requests == 6 and gate.interrupted
