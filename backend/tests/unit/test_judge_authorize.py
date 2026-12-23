import json
from pathlib import Path

import pytest

from tests.evaluation.budget import BudgetExhaustedError
from tests.evaluation.judge.authorize import authorize, settle
from tests.evaluation.safety import HarnessRefusedError


def ledger(tmp_path: Path, total: int, spent: int = 0) -> Path:
    path = tmp_path / "ledger.json"
    path.write_text(
        json.dumps({"authorised_total": total, "spent": spent, "entries": []}), encoding="utf-8"
    )
    return path


def ask(**more: object) -> None:
    values: dict[str, object] = {
        "base_url": None,
        "allow_real_judge": True,
        "ledger": None,
        "max_requests": 10,
        "date": "2026-12-21",
        "revision": "abc",
        "note": "n",
    }
    values.update(more)
    authorize(**values)  # type: ignore[arg-type]


def test_the_real_judge_needs_the_flag_and_a_ledger(tmp_path: Path) -> None:
    with pytest.raises(HarnessRefusedError, match="allow-real-judge"):
        ask(allow_real_judge=False, ledger=ledger(tmp_path, 100))
    with pytest.raises(HarnessRefusedError, match="ledger"):
        ask()


def test_only_a_loopback_address_replaces_the_provider(tmp_path: Path) -> None:
    ask(base_url="http://127.0.0.1:8999", allow_real_judge=False)  # a stub costs nothing
    for url in ("http://example.com", "http://127.0.0.1.example.com", "http://user@evil.test"):
        with pytest.raises(HarnessRefusedError, match="loopback"):
            ask(base_url=url, allow_real_judge=False)


def test_the_cap_is_reserved_then_settled_and_the_authorisation_is_used_once(
    tmp_path: Path,
) -> None:
    path = ledger(tmp_path, 100)
    ask(ledger=path, max_requests=40)
    assert json.loads(path.read_text(encoding="utf-8"))["spent"] == 40
    settle(path, reserved=40, requests=7)
    assert json.loads(path.read_text(encoding="utf-8"))["spent"] == 7
    with pytest.raises(BudgetExhaustedError):
        ask(ledger=path, max_requests=1)


def test_a_cap_over_what_is_left_is_refused_before_anything(tmp_path: Path) -> None:
    path = ledger(tmp_path, 100, spent=95)
    with pytest.raises(BudgetExhaustedError):
        ask(ledger=path, max_requests=10)
    assert json.loads(path.read_text(encoding="utf-8"))["spent"] == 95
