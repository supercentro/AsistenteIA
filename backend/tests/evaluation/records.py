"""Which failed answer calls are worth one more attempt, and the record of every one of them."""

import asyncio
import json
from pathlib import Path
from typing import Any

from app.services.llm_service import _status_code
from tests.evaluation.judge.gate import TRANSIENT_STATUS
from tests.evaluation.judge.resume import write_atomically

# Base classes of the errors of a transport that never got an answer, by name: the client
# library may be built on more than one HTTP package.
_TRANSPORT = frozenset({"TransportError", "ClientConnectionError"})


def is_transient(error: BaseException) -> bool:
    """A failure that passes by itself: no connection, no answer in time, or a busy provider.
    A cancelled call is the deadline of the application. Anything else would fail again."""
    if isinstance(error, (TimeoutError, ConnectionError, asyncio.CancelledError)):
        return True
    if any(base.__name__ in _TRANSPORT for base in type(error).__mro__):
        return True
    return _status_code(error) in TRANSIENT_STATUS


def outcome_of(error: BaseException) -> str:
    """The type and status of a failure, never its message: it can echo what was sent."""
    if isinstance(error, asyncio.CancelledError):
        return "deadline"
    code = _status_code(error)
    return type(error).__name__ if code is None else f"{type(error).__name__}:{code}"


class Records:
    """One line per provider request, saved at once: a killed run keeps what it sent."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def add(self, record: dict[str, Any]) -> None:
        held = json.loads(self._path.read_text("utf-8")) if self._path.exists() else []
        held.append(record)
        write_atomically(self._path, json.dumps(held, indent=1) + "\n")
