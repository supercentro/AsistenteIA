"""Every writing command and every refusal of the command line, run as a real process with no
logging configured by the caller, leaves one line on standard error (change
`operator-audit-and-cli-guard`, PR-1). The line carries the command, the result and at most the
account id or a count: never an email, a password, a hash, a secret or a database URL."""

import re
import subprocess
from pathlib import Path

from sqlalchemy import text

from app.core.database import create_db_engine
from tests.integration.test_cli_process import SEED_ENV, run_cli

PASSWORD = "operator-log-password-1"
NEW_PASSWORD = "operator-log-password-2"
MFA_KEY = "operator-log-master-key-0123456789abcdefghij"
ADMIN = "log.admin@example.com"
TEACHER = "log.teacher@example.com"


def log_lines(result: subprocess.CompletedProcess[str]) -> list[str]:
    assert "operator command=" not in result.stdout
    return [
        line.split("app.cli ", 1)[1]
        for line in result.stderr.splitlines()
        if "operator command=" in line
    ]


def account_id(url: str, email: str) -> str:
    engine = create_db_engine(url)
    try:
        with engine.connect() as conn:
            found = conn.execute(text("SELECT id FROM users WHERE email = :e"), {"e": email})
            return str(found.scalar_one())
    finally:
        engine.dispose()


def assert_nothing_sensitive(url: str, lines: list[str]) -> None:
    joined = "\n".join(lines)
    for value in (
        ADMIN,
        TEACHER,
        "@",
        PASSWORD,
        NEW_PASSWORD,
        MFA_KEY,
        "argon2",
        "otpauth",
        "postgresql",
        url,
    ):
        assert value not in joined


def test_every_account_command_leaves_one_line(clean_db: str, tmp_path: Path) -> None:
    mfa = {"MFA_MASTER_KEY": MFA_KEY}
    seen: list[str] = []
    shown: list[str] = []

    def one_line(args: list[str], *, stdin: str = "") -> str:
        result = run_cli(clean_db, tmp_path, args, extra_env=mfa, stdin=stdin)
        assert result.returncode == 0, result.stderr
        lines = log_lines(result)
        assert len(lines) == 1 and len(result.stderr.splitlines()) == 1, result.stderr
        seen.extend(lines)
        shown.extend(re.findall(r"Base32 \(shown once\): (\S+)", result.stdout))
        return lines[0]

    stdin = PASSWORD + "\n"
    teacher_line = one_line(["create-teacher", "--email", TEACHER, "--password-stdin"], stdin=stdin)
    admin_line = one_line(["create-admin", "--email", ADMIN, "--password-stdin"], stdin=stdin)
    admin = account_id(clean_db, ADMIN)
    assert teacher_line == (
        f"operator command=create-teacher id={account_id(clean_db, TEACHER)} result=ok"
    )
    assert admin_line == f"operator command=create-admin id={admin} result=ok"

    for command, stdin_value, extra in (
        ("admin-reset-password", NEW_PASSWORD + "\n", ["--password-stdin"]),
        ("admin-disable", "", []),
        ("admin-enable", "", []),
        ("admin-revoke-sessions", "", []),
        ("admin-mfa-enroll", "", []),
        ("admin-mfa-reset", "", []),
    ):
        line = one_line([command, "--email", ADMIN, *extra], stdin=stdin_value)
        assert line == f"operator command={command} id={admin} result=ok"

    assert one_line(["llm-usage-purge"]) == "operator command=llm-usage-purge count=0 result=ok"
    assert_nothing_sensitive(clean_db, seen)
    assert len(shown) == 1 and not [line for line in seen if shown[0] in line]


def test_seed_logs_the_number_of_accounts_created(clean_db: str, tmp_path: Path) -> None:
    first = run_cli(clean_db, tmp_path, ["seed"], extra_env=SEED_ENV)
    second = run_cli(clean_db, tmp_path, ["seed"], extra_env=SEED_ENV)

    assert log_lines(first) == ["operator command=seed count=2 result=ok"]
    assert log_lines(second) == ["operator command=seed count=0 result=ok"]


def test_every_refusal_leaves_one_line_without_an_account(clean_db: str, tmp_path: Path) -> None:
    stdin = PASSWORD + "\n"
    create = ["create-teacher", "--email", TEACHER, "--password-stdin"]
    assert run_cli(clean_db, tmp_path, create, stdin=stdin).returncode == 0

    cases: list[tuple[list[str], str, dict[str, str]]] = [
        (create, stdin, {}),  # duplicate
        (["create-admin", "--email", ADMIN, "--password-stdin"], "short\n", {}),
        (["admin-disable", "--email", TEACHER], "", {}),  # another role
        (["admin-disable", "--email", ADMIN], "", {}),  # no account
        (["seed"], "", {**SEED_ENV, "APP_ENV": "production"}),
    ]
    seen: list[str] = []
    for args, stdin_value, extra in cases:
        result = run_cli(clean_db, tmp_path, args, stdin=stdin_value, extra_env=extra)
        assert result.returncode == 1
        assert log_lines(result) == [f"operator command={args[0]} result=refused"]
        seen.extend(log_lines(result))
    assert_nothing_sensitive(clean_db, seen)


def test_an_unreachable_database_is_logged_as_a_failure(clean_db: str, tmp_path: Path) -> None:
    unreachable = "postgresql+psycopg://nobody:not-a-real-password@127.0.0.1:1/none"

    result = run_cli(unreachable, tmp_path, ["admin-disable", "--email", ADMIN])

    assert result.returncode != 0
    assert log_lines(result) == ["operator command=admin-disable result=failed"]
    assert "not-a-real-password" not in result.stderr
