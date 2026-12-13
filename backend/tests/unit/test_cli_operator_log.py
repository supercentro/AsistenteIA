"""The operator log line of the administrative commands that needs no database (change
`operator-audit-and-cli-guard`, PR-1): refusals before a session and the database commands."""

import logging
import subprocess
import sys
from pathlib import Path

import pytest

import app.cli
import app.db_admin.commands

BACKEND_DIR = Path(__file__).resolve().parents[2]
TYPED = "typed-secret-value-1"


def run_process(tmp_path: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    """An empty directory and a minimal environment: no URL, no .env file, no logging set up."""
    import os

    env = {
        key: value
        for key, value in os.environ.items()
        if key in {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "TEMP", "TMP", "HOME", "USERPROFILE"}
    }
    env["PYTHONPATH"] = str(BACKEND_DIR)
    return subprocess.run(  # noqa: S603 - fixed arguments, test-only
        [sys.executable, "-m", "app.cli", *args],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env=env,
        timeout=60,
        check=False,
    )


def log_lines(stderr: str) -> list[str]:
    return [line for line in stderr.splitlines() if "operator command=" in line]


@pytest.mark.parametrize(
    ("args", "command"),
    [
        (["create-admin"], "create-admin"),
        (["admin-disable", "--email", "a@example.com", "--password", TYPED], "admin-disable"),
        ([TYPED], "unknown"),
    ],
)
def test_an_argument_error_is_logged_without_the_arguments(
    tmp_path: Path, args: list[str], command: str
) -> None:
    result = run_process(tmp_path, args)

    lines = log_lines(result.stderr)
    assert result.returncode == 2
    assert len(lines) == 1 and lines[0].endswith(f"operator command={command} result=refused")
    assert TYPED not in lines[0] and "example.com" not in lines[0]


@pytest.mark.parametrize("command", ["create-admin", "admin-disable", "db-grants", "db-verify"])
def test_a_missing_configuration_is_logged_as_a_refusal(tmp_path: Path, command: str) -> None:
    args = [command] if command.startswith("db-") else [command, "--email", "a@example.com"]

    result = run_process(tmp_path, args)

    lines = log_lines(result.stderr)
    assert result.returncode == 1
    assert len(lines) == 1 and lines[0].endswith(f"operator command={command} result=refused")
    assert log_lines(result.stdout) == []


def test_help_logs_nothing(tmp_path: Path) -> None:
    result = run_process(tmp_path, ["create-admin", "--help"])

    assert result.returncode == 0
    assert log_lines(result.stderr) == []


def test_a_successful_database_command_is_logged_and_the_logger_is_restored(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(app.db_admin.commands, "_dispatch", lambda *_args: 0)
    logger = logging.getLogger("app.cli")
    before = (logger.level, logger.propagate, list(logger.handlers))

    assert app.cli.main(["db-grants"]) == 0

    captured = capsys.readouterr()
    assert [line.split("app.cli ")[1] for line in log_lines(captured.err)] == [
        "operator command=db-grants result=ok"
    ]
    assert captured.out == ""
    assert (logger.level, logger.propagate, list(logger.handlers)) == before
