"""Whether a scoring run may send requests (spec: judge requests are explicit and bounded)."""

from pathlib import Path
from urllib.parse import urlsplit

from tests.evaluation.budget import load_ledger, require_budget, reserve_run, settle_run
from tests.evaluation.safety import HarnessRefusedError

LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def authorize(
    *,
    base_url: str | None,
    allow_real_judge: bool,
    ledger: Path | None,
    max_requests: int,
    date: str,
    revision: str,
    note: str,
) -> None:
    """A stub on loopback needs nothing; the provider needs the flag and an unused authorisation.

    The whole cap is reserved before the first request, so a killed process leaves it spent.
    """
    if base_url is not None:
        parts = urlsplit(base_url)
        if parts.hostname not in LOOPBACK or parts.username is not None:
            raise HarnessRefusedError("--stub-url must be a loopback address")
        return
    if not allow_real_judge:
        raise HarnessRefusedError("the real judge is only used with --allow-real-judge")
    if ledger is None:
        raise HarnessRefusedError("--ledger is required with the real judge")
    require_budget(load_ledger(ledger), max_requests)
    reserve_run(ledger, calls=max_requests, date=date, mode="judge", revision=revision, note=note)


def settle(ledger: Path, *, reserved: int, requests: int) -> None:
    settle_run(ledger, reserved=reserved, calls=requests)
