"""The door every judge request goes through: cap, pacing, one retry and stop after failures.

The adapter hands each call to `call`, so that every HTTP request that leaves the process, the
retry included, is admitted and counted here. Retries of the library are disabled.
"""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

from tests.evaluation.safety import HarnessRefusedError

MAX_FAILURES_IN_A_ROW = 3  # calls, each after its retry
# Worth sending again; any other error status would be answered the same way.
TRANSIENT_STATUS = frozenset({429, 500, 502, 503, 504})
RETRY_WAIT_SECONDS = 30.0
Response = TypeVar("Response")
# More than the metrics of one case, so that one odd answer does not end the run.
MAX_UNUSABLE_IN_A_ROW = 4


class GateClosedError(HarnessRefusedError):
    """The request is not sent; the message says why."""


class RequestGate:
    def __init__(
        self,
        cap: int,
        *,
        pause_seconds: float = 0.0,
        retry_wait_seconds: float = RETRY_WAIT_SECONDS,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if cap < 0:
            raise ValueError("the cap cannot be negative")
        self.cap = cap
        self.requests = 0
        self.closed: str | None = None
        self.interrupted = False  # closed by the cap or by failed requests, not by the answers
        self.failed_calls = 0  # lost to a transient failure, retry included
        self.rejected = 0  # answered with an error status that is not sent again
        self.refused = 0  # requests never sent because the gate was closed
        self._retry_wait = retry_wait_seconds
        self._unusable = 0
        self._pause = pause_seconds
        self._sleep = sleep
        self._failures = 0
        self._lock = asyncio.Lock()

    async def admit(self) -> None:
        async with self._lock:
            if self.closed is None and self.requests >= self.cap:
                self.closed = f"cap of {self.cap} requests reached"
                self.interrupted = True
            if self.closed is not None:
                self.refused += 1
                raise GateClosedError(self.closed)
            if self.requests and self._pause > 0:
                await self._sleep(self._pause)
            self.requests += 1

    async def call(
        self,
        attempt: Callable[[], Awaitable[Response]],
        *,
        status: Callable[[Response], int],
    ) -> Response:
        """One request of the judge, sent again once if it failed for a passing reason."""
        await self.admit()
        retried = False
        while True:
            try:
                response = await attempt()
            except Exception:
                if retried or not self._room_to_retry():
                    self.record(ok=False)
                    raise
            else:
                code = status(response)
                transient = code in TRANSIENT_STATUS
                if not transient or retried or not self._room_to_retry():
                    self.record(ok=code < 400, transient=transient)
                    return response
            retried = True
            await self._sleep(self._retry_wait)
            await self.admit()

    def _room_to_retry(self) -> bool:
        return self.closed is None and self.requests < self.cap

    def record(self, *, ok: bool, transient: bool = True) -> None:
        if not ok and transient:
            self.failed_calls += 1
        elif not ok:
            self.rejected += 1
        self._failures = 0 if ok else self._failures + 1
        if self._failures >= MAX_FAILURES_IN_A_ROW and self.closed is None:
            self.closed = f"stopped after {MAX_FAILURES_IN_A_ROW} failed calls in a row"
            self.interrupted = True

    @property
    def provider_failures(self) -> int:
        """Calls that got no answer to judge: none of them is a result of the judge."""
        return self.failed_calls + self.rejected

    def judged(self, *, ok: bool) -> None:
        """The outcome of one metric: a usable score or not."""
        self._unusable = 0 if ok else self._unusable + 1
        if self._unusable >= MAX_UNUSABLE_IN_A_ROW and self.closed is None:
            self.closed = f"stopped after {MAX_UNUSABLE_IN_A_ROW} metrics without a usable result"
