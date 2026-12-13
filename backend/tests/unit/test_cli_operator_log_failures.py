"""One line per command, with a true result, when something fails part way (change
`operator-audit-and-cli-guard`, PR-1, findings of the adversarial review). No database."""

import contextlib
import io
from collections.abc import Callable
from typing import Any, cast

import pytest

import app.cli
import app.db_admin.commands
from app.core.config import CliSettings
from app.core.security import PasswordService
from app.db_admin.adopt import AdoptRefusedError
from app.db_admin.errors import DbAdminError


class FakeSession:
    def __init__(self, commit: BaseException | None = None, rollback: bool = False) -> None:
        self._commit = commit
        self._rollback = rollback

    def commit(self) -> None:
        if self._commit is not None:
            raise self._commit

    def rollback(self) -> None:
        if self._rollback:
            raise OSError("connection lost")

    def close(self) -> None:
        pass


class FakeUsage:
    def __init__(self, _session: object) -> None:
        pass

    def delete_before(self, _moment: object) -> int:
        return 3


def settings() -> CliSettings:
    return CliSettings(
        cli_database_url="postgresql+psycopg://u:not-a-password@h/db", app_env="production"
    )


def run_logged(args: list[str], session: FakeSession, out: Callable[[str], None] = print) -> int:
    with app.cli._operator_log():
        return app.cli.run(
            args,
            settings=settings(),
            session_factory=cast(Any, lambda: session),
            passwords=PasswordService(),
            env={},
            stdin=io.StringIO(""),
            prompt_password=lambda _label: "",
            out=out,
            err=lambda _message: None,
        )


def lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return [
        line.split("app.cli ", 1)[1]
        for line in capsys.readouterr().err.splitlines()
        if "operator command=" in line
    ]


@pytest.fixture(autouse=True)
def usage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.cli, "LLMUsageRepository", FakeUsage)


@pytest.mark.parametrize("error", [RuntimeError("commit"), KeyboardInterrupt()])
def test_a_commit_that_does_not_happen_is_one_failed_line(
    error: BaseException, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(type(error)):
        run_logged(["llm-usage-purge"], FakeSession(commit=error))

    assert lines(capsys) == ["operator command=llm-usage-purge result=failed"]


def test_a_failure_after_the_commit_keeps_the_single_ok_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def closed_pipe(_message: str) -> None:
        raise BrokenPipeError

    with pytest.raises(BrokenPipeError):
        run_logged(["llm-usage-purge"], FakeSession(), out=closed_pipe)

    assert lines(capsys) == ["operator command=llm-usage-purge count=3 result=ok"]


def test_a_refusal_is_logged_even_if_the_rollback_fails(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(OSError, match="connection lost"):
        run_logged(["seed"], FakeSession(rollback=True))

    assert lines(capsys) == ["operator command=seed result=refused"]


def test_two_commands_in_one_process_each_log_their_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    run_logged(["llm-usage-purge"], FakeSession())
    run_logged(["llm-usage-purge"], FakeSession())

    assert len(lines(capsys)) == 2


@pytest.mark.parametrize(
    ("outcome", "result"),
    [
        (AdoptRefusedError("sessions exist"), "refused"),
        (DbAdminError("grants failed and were rolled back"), "failed"),
        (KeyboardInterrupt(), "failed"),
        (ValueError("unexpected"), "failed"),
        (1, "failed"),
        (0, "ok"),
    ],
)
def test_the_result_of_a_database_command(
    outcome: BaseException | int,
    result: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def dispatch(*_args: object) -> int:
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    monkeypatch.setattr(app.db_admin.commands, "_dispatch", dispatch)

    with contextlib.suppress(KeyboardInterrupt, ValueError):
        app.cli.main(["db-migrate"])

    assert lines(capsys) == [f"operator command=db-migrate result={result}"]


def test_a_failure_before_the_session_is_logged(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def unreadable(_path: str) -> dict[str, str]:
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")

    monkeypatch.setattr(app.cli, "load_cli_settings", settings)
    monkeypatch.setattr(app.cli, "dotenv_values", unreadable)

    with pytest.raises(UnicodeDecodeError):
        app.cli.main(["admin-disable", "--email", "a@example.com"])

    assert lines(capsys) == ["operator command=admin-disable result=failed"]
