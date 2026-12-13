"""A refusal that arrives after something changed is not logged as `refused` (change
`operator-audit-and-cli-guard`, PR-1, second adversarial review). No database."""

from typing import Any

import pytest

import app.cli
import app.db_admin.adopt as adopt
from app.db_admin.errors import DbAdminError, DbRefusedError


class Cursor:
    def fetchone(self) -> tuple[str]:
        return ("admin",)


class Connection:
    def __enter__(self) -> "Connection":
        return self

    def __exit__(self, *_args: object) -> None:
        pass

    def execute(self, *_args: object) -> Cursor:
        return Cursor()


@pytest.fixture
def cluster(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    state: dict[str, Any] = {"owned": {}, "sessions": 0}
    monkeypatch.setattr(adopt, "connect", lambda *_a, **_k: Connection())
    monkeypatch.setattr(adopt, "_runtime_sessions", lambda *_a: state["sessions"])
    monkeypatch.setattr(adopt, "_connectable_databases", lambda *_a: ["app"])
    monkeypatch.setattr(adopt, "_owned_by_database", lambda *_a: state["owned"])
    return state


def rollback(remove_roles: bool = False) -> None:
    adopt.rollback_adoption(
        "postgresql://a:b@h/postgres", database="app", remove_roles=remove_roles
    )


def test_a_refusal_before_the_first_change_is_a_refusal(cluster: dict[str, Any]) -> None:
    cluster["sessions"] = 1

    with pytest.raises(adopt.AdoptRefusedError) as error:
        rollback()

    assert not isinstance(error.value, adopt.AdoptChangedError)


def test_ownership_left_after_the_reassignment(cluster: dict[str, Any]) -> None:
    cluster["owned"] = {"app": 1}

    with pytest.raises(adopt.AdoptChangedError):
        rollback()


def test_a_role_removal_refused_after_the_reassignment(
    cluster: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_args: object) -> list[str]:
        raise adopt.AdoptRefusedError("role still owns objects")

    monkeypatch.setattr(adopt, "_drop_roles", refuse)

    with pytest.raises(adopt.AdoptChangedError, match="still owns"):
        rollback(remove_roles=True)


@pytest.mark.parametrize(
    ("error", "result"),
    [
        (adopt.AdoptChangedError("after the change"), "failed"),
        (DbRefusedError("wrong identity"), "refused"),
        (DbAdminError("step failed"), "failed"),
    ],
)
def test_the_line_for_each_kind(
    error: Exception,
    result: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def dispatch(*_args: object) -> int:
        raise error

    monkeypatch.setattr("app.db_admin.commands._dispatch", dispatch)

    assert app.cli.main(["db-adopt"]) == 1

    assert capsys.readouterr().err.count(f"command=db-adopt result={result}") == 1


@pytest.mark.parametrize(
    "args",
    [["db-adopt", "--remove-roles"], ["db-bootstrap", "--database", "postgres"]],
)
def test_a_command_line_that_cannot_run_is_refused(
    args: list[str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    secret = "x" * 24
    for name in ("MIGRATOR", "APP", "WORKER", "CLI"):
        monkeypatch.setenv(f"DB_{name}_PASSWORD", secret)
    monkeypatch.setenv("ADMIN_DATABASE_URL", f"postgresql+psycopg://a:{secret}@h:1/postgres")

    assert app.cli.main(args) == 1

    assert capsys.readouterr().err.count(f"command={args[0]} result=refused") == 1
