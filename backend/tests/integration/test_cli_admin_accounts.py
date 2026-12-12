"""Operator commands on administrator accounts (change `admin-security`, PR-1, AS-7).

`admin-reset-password`, `admin-disable`, `admin-enable` and `admin-revoke-sessions` accept only an
account with role `admin`, change nothing else, never print a password, a hash or a token, and give
one and the same refusal for a missing account and for an account of another role.
"""

import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.database import create_db_engine
from app.core.security import PasswordService
from tests.integration.helpers import bearer, login_token
from tests.integration.test_cli import STRONG, Cli
from tests.integration.test_cli import cli as cli  # noqa: F401  (fixture)

NEW_PASSWORD = "another-strong-password-2"
ADMIN = "admin@example.com"
Row = tuple[str, str, str, int, bool]


def table(url: str) -> list[Row]:
    engine = create_db_engine(url)
    try:
        with engine.connect() as conn:
            return [
                (r[0], r[1], r[2], r[3], r[4])
                for r in conn.execute(
                    text(
                        "SELECT email, role::text, password_hash, token_version, "
                        "disabled_at IS NOT NULL FROM users ORDER BY email"
                    )
                )
            ]
    finally:
        engine.dispose()


def enroll(url: str, email: str) -> None:
    """Give the administrator a factor directly (the enrolment command has its own tests), so
    that its sign-in reaches the second step and `login_token` can complete it."""
    engine = create_db_engine(url)
    try:
        with engine.begin() as conn:
            conn.execute(text("UPDATE users SET mfa_generation = 1 WHERE email = :e"), {"e": email})
    finally:
        engine.dispose()


def row(url: str, email: str) -> Row:
    return next(r for r in table(url) if r[0] == email)


@pytest.fixture
def seeded(cli: Cli) -> Cli:
    assert cli(["create-admin", "--email", ADMIN]) == 0
    assert cli(["create-teacher", "--email", "teacher@example.com"]) == 0
    cli.out.clear()
    cli.err.clear()
    return cli


def test_reset_password_changes_only_the_hash_and_revokes(seeded: Cli) -> None:
    before = row(seeded.database_url, ADMIN)
    others = [r for r in table(seeded.database_url) if r[0] != ADMIN]

    code = seeded(
        ["admin-reset-password", "--email", ADMIN, "--password-stdin"], stdin=NEW_PASSWORD + "\n"
    )

    after = row(seeded.database_url, ADMIN)
    assert code == 0
    assert after[2] != before[2] and after[2].startswith("$argon2id$")
    assert PasswordService().verify(NEW_PASSWORD, after[2])
    assert not PasswordService().verify(STRONG, after[2])
    assert (after[1], after[3], after[4]) == (before[1], before[3] + 1, before[4])
    assert [r for r in table(seeded.database_url) if r[0] != ADMIN] == others
    for secret in (NEW_PASSWORD, STRONG, after[2], before[2]):
        assert secret not in seeded.output


def test_a_weak_password_changes_nothing(seeded: Cli) -> None:
    before = table(seeded.database_url)

    assert seeded(["admin-reset-password", "--email", ADMIN, "--password-stdin"], stdin="x\n") == 1

    assert table(seeded.database_url) == before


def test_disable_marks_the_account_revokes_and_keeps_the_row(seeded: Cli) -> None:
    before = row(seeded.database_url, ADMIN)

    assert seeded(["admin-disable", "--email", ADMIN]) == 0

    after = row(seeded.database_url, ADMIN)
    assert (after[4], after[3]) == (True, before[3] + 1)
    assert after[:3] == before[:3]  # email, role and hash are untouched
    assert "$argon2" not in seeded.output


def test_disabling_twice_is_harmless_and_enable_reverses_it(seeded: Cli) -> None:
    assert seeded(["admin-disable", "--email", ADMIN]) == 0
    assert seeded(["admin-disable", "--email", ADMIN]) == 0
    disabled = row(seeded.database_url, ADMIN)

    assert seeded(["admin-enable", "--email", ADMIN]) == 0

    enabled = row(seeded.database_url, ADMIN)
    assert (disabled[4], enabled[4]) == (True, False)
    assert enabled[3] == disabled[3]  # the tokens of before the disabling stay refused


def test_revoke_sessions_only_moves_the_version(seeded: Cli) -> None:
    before = row(seeded.database_url, ADMIN)

    assert seeded(["admin-revoke-sessions", "--email", ADMIN]) == 0

    after = row(seeded.database_url, ADMIN)
    assert after == (*before[:3], before[3] + 1, before[4])


COMMANDS = ["admin-reset-password", "admin-disable", "admin-enable", "admin-revoke-sessions"]


@pytest.mark.parametrize("command", COMMANDS)
def test_a_teacher_a_missing_account_and_a_bad_email_change_nothing(
    seeded: Cli, command: str
) -> None:
    before = table(seeded.database_url)
    messages = []
    for email in ("teacher@example.com", "ghost@example.com"):
        seeded.out.clear()
        seeded.err.clear()
        argv = [command, "--email", email]
        if command == "admin-reset-password":
            argv.append("--password-stdin")
        assert seeded(argv, stdin=NEW_PASSWORD + "\n") == 1
        messages.append(seeded.output)

    assert messages[0] == messages[1]  # no way to tell a teacher from a missing account
    assert "teacher" not in messages[0].lower()
    argv = [command, "--email", "not-an-email"]
    if command == "admin-reset-password":
        argv.append("--password-stdin")
    assert seeded(argv, stdin=NEW_PASSWORD + "\n") == 1
    assert table(seeded.database_url) == before


def test_the_only_administrator_can_be_disabled_and_another_can_still_be_created(
    seeded: Cli,
) -> None:
    assert seeded(["admin-disable", "--email", ADMIN]) == 0

    assert seeded(["create-admin", "--email", "second@example.com"]) == 0


def test_every_command_leaves_the_token_of_the_account_refused(
    seeded: Cli, client: TestClient
) -> None:
    enroll(seeded.database_url, ADMIN)
    token = login_token(client, ADMIN, STRONG)
    assert client.get("/api/v1/users/me", headers=bearer(token)).status_code == 200

    assert seeded(["admin-revoke-sessions", "--email", ADMIN]) == 0

    assert client.get("/api/v1/users/me", headers=bearer(token)).status_code == 401
    token = login_token(client, ADMIN, STRONG)
    assert seeded(["admin-disable", "--email", ADMIN]) == 0
    assert client.get("/api/v1/users/me", headers=bearer(token)).status_code == 401
    login = client.post("/api/v1/auth/login", json={"email": ADMIN, "password": STRONG})
    assert login.status_code == 401
    assert seeded(["admin-enable", "--email", ADMIN]) == 0
    assert client.get("/api/v1/users/me", headers=bearer(token)).status_code == 401  # still revoked
    fresh = login_token(client, ADMIN, STRONG)
    assert client.get("/api/v1/users/me", headers=bearer(fresh)).status_code == 200


def test_an_operator_command_is_logged_with_its_name_and_id_only(
    seeded: Cli, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="app.cli"):
        assert seeded(["admin-disable", "--email", ADMIN]) == 0

    assert "operator command=admin-disable id=" in caplog.text
    assert ADMIN not in caplog.text and "$argon2" not in caplog.text
