"""One writer of the pipeline ledger at a time: a check and its reservation cannot interleave."""

import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from tests.evaluation.safety import HarnessRefusedError

ATTEMPTS, PAUSE = 20, 0.1


@contextmanager
def ledger_lock(ledger: Path) -> Iterator[None]:
    path = ledger.with_name(ledger.name + ".lock")
    for _ in range(ATTEMPTS):
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            time.sleep(PAUSE)
    else:
        raise HarnessRefusedError(
            f"the ledger is locked by {path.name}: delete it only if no run is in progress"
        )
    try:
        yield
    finally:
        path.unlink(missing_ok=True)
