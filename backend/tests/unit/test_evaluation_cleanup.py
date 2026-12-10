"""A failed cleanup of the harness says how many rows stayed and why."""

import uuid

import pytest

from tests.evaluation import runner


def test_a_failed_cleanup_says_how_many_rows_and_why(monkeypatch: pytest.MonkeyPatch) -> None:
    def failing(url: str, statement: str, **params: object) -> None:
        raise RuntimeError("relation does not exist")

    monkeypatch.setattr(runner, "_sql", failing)
    created = runner._Created()
    created.subjects.append(uuid.uuid4())
    created.users.append(uuid.uuid4())
    (message,) = runner._cleanup("url", created)
    assert message.startswith("cleanup left 2 synthetic rows behind")
    assert "RuntimeError" in message
