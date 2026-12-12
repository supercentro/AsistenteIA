"""`admin-mfa-enroll` and `admin-mfa-reset` (change `admin-security`, PR-2, AS-3 and AS-7).

The secret is shown once, by the enrolment command only, and is never stored: the database keeps
a generation number. A reset invalidates earlier codes, revokes the tokens and keeps the next
secret different from every earlier one. Fictitious accounts and a fixed test key only.
"""

import logging
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core import mfa
from app.core.config import CliSettings
from app.core.database import create_db_engine
from tests.constants import TEST_MFA_KEY
from tests.integration.helpers import bearer
from tests.integration.test_cli import STRONG, Cli
from tests.integration.test_cli import cli as cli  # noqa: F401  (fixture)

ADMIN = "admin@example.com"
URI_PREFIX = "Provisioning URI (shown once): "
SECRET_PREFIX = "Secret, Base32 (shown once): "


def with_key(cli: Cli) -> CliSettings:
    return CliSettings(
        cli_database_url=cli.database_url, app_env="test", mfa_master_key=TEST_MFA_KEY
    )


def state(url: str, email: str) -> tuple[uuid.UUID, int | None, int, int, bool]:
    engine = create_db_engine(url)
    try:
        with engine.connect() as conn:
            found = conn.execute(
                text(
                    "SELECT id, mfa_generation, token_version, mfa_failed_count, "
                    "mfa_locked_until IS NOT NULL FROM users WHERE email = :e"
                ),
                {"e": email},
            ).one()
            return (found[0], found[1], found[2], found[3], found[4])
    finally:
        engine.dispose()


def shown_secret(cli: Cli) -> str:
    lines = [line for line in cli.out if line.startswith(SECRET_PREFIX)]
    assert len(lines) == 1
    return lines[0].removeprefix(SECRET_PREFIX)


@pytest.fixture
def seeded(cli: Cli) -> Cli:
    assert cli(["create-admin", "--email", ADMIN]) == 0
    assert cli(["create-teacher", "--email", "teacher@example.com"]) == 0
    cli.out.clear()
    cli.err.clear()
    return cli


def test_enrolment_shows_the_secret_once_and_stores_only_a_generation(seeded: Cli) -> None:
    account = state(seeded.database_url, ADMIN)[0]

    code = seeded(["admin-mfa-enroll", "--email", ADMIN], settings=with_key(seeded))

    assert code == 0, seeded.err
    secret = mfa.derive_secret(TEST_MFA_KEY.encode(), account, 1)
    assert shown_secret(seeded) == mfa.base32_secret(secret)
    uri = next(line for line in seeded.out if line.startswith(URI_PREFIX)).removeprefix(URI_PREFIX)
    assert uri == mfa.provisioning_uri(secret, str(account)) and ADMIN not in seeded.output
    assert state(seeded.database_url, ADMIN)[1] == 1  # a number, not the secret
    engine = create_db_engine(seeded.database_url)
    try:
        with engine.connect() as conn:
            dump = conn.execute(text("SELECT row_to_json(u)::text FROM users u")).scalars().all()
    finally:
        engine.dispose()
    assert not [d for d in dump if mfa.base32_secret(secret) in d or TEST_MFA_KEY in d]


def test_the_enrolled_administrator_can_then_sign_in_with_the_code(
    seeded: Cli, client: TestClient
) -> None:
    assert seeded(["admin-mfa-enroll", "--email", ADMIN], settings=with_key(seeded)) == 0
    account = state(seeded.database_url, ADMIN)[0]
    challenge = client.post("/api/v1/auth/login", json={"email": ADMIN, "password": STRONG}).json()[
        "challenge"
    ]
    code = mfa.totp(mfa.derive_secret(TEST_MFA_KEY.encode(), account, 1), mfa.time_step())
    token = client.post("/api/v1/auth/mfa/verify", json={"challenge": challenge, "code": code})

    assert token.status_code == 200
    assert (
        client.get("/api/v1/users/me", headers=bearer(token.json()["access_token"])).status_code
        == 200
    )


def test_enrolling_twice_is_refused_until_a_reset(seeded: Cli) -> None:
    assert seeded(["admin-mfa-enroll", "--email", ADMIN], settings=with_key(seeded)) == 0
    seeded.out.clear()

    assert seeded(["admin-mfa-enroll", "--email", ADMIN], settings=with_key(seeded)) != 0

    assert "already has a second factor" in "".join(seeded.err)
    assert SECRET_PREFIX not in seeded.output and state(seeded.database_url, ADMIN)[1] == 1


def test_a_teacher_a_missing_account_and_a_missing_key_change_nothing(seeded: Cli) -> None:
    for email in ("teacher@example.com", "ghost@example.com"):
        seeded.out.clear()
        seeded.err.clear()
        assert seeded(["admin-mfa-enroll", "--email", email], settings=with_key(seeded)) != 0
        assert "No administrator account matches" in "".join(seeded.err)
        assert "".join(seeded.out) == ""  # nothing is shown, only refused
    assert state(seeded.database_url, "teacher@example.com")[1] is None

    seeded.err.clear()
    assert seeded(["admin-mfa-enroll", "--email", ADMIN]) != 0  # no MFA_MASTER_KEY in the settings
    assert "MFA_MASTER_KEY" in "".join(seeded.err) and TEST_MFA_KEY not in "".join(seeded.err)
    assert state(seeded.database_url, ADMIN)[1] is None


def test_reset_invalidates_the_codes_revokes_and_the_next_secret_is_different(seeded: Cli) -> None:
    assert seeded(["admin-mfa-enroll", "--email", ADMIN], settings=with_key(seeded)) == 0
    first = shown_secret(seeded)
    seeded.out.clear()
    before = state(seeded.database_url, ADMIN)

    assert seeded(["admin-mfa-reset", "--email", ADMIN]) == 0

    after = state(seeded.database_url, ADMIN)
    assert after[1] == -1 and after[2] == before[2] + 1  # unenrolled, tokens revoked
    assert seeded.output == f"Reset the second factor of administrator id={before[0]}"
    assert seeded(["admin-mfa-enroll", "--email", ADMIN], settings=with_key(seeded)) == 0
    assert state(seeded.database_url, ADMIN)[1] == 2 and shown_secret(seeded) != first


def test_reset_of_a_never_enrolled_administrator_and_of_other_roles(seeded: Cli) -> None:
    assert seeded(["admin-mfa-reset", "--email", ADMIN]) == 0
    assert state(seeded.database_url, ADMIN)[1] is None  # still never enrolled
    seeded.err.clear()

    assert seeded(["admin-mfa-reset", "--email", "teacher@example.com"]) != 0
    assert "No administrator account matches" in "".join(seeded.err)


def test_revoking_sessions_clears_a_lock_of_the_factor(seeded: Cli) -> None:
    engine = create_db_engine(seeded.database_url)
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE users SET mfa_failed_count = 4, "
                    "mfa_locked_until = now() + interval '1 hour' WHERE email = :e"
                ),
                {"e": ADMIN},
            )
    finally:
        engine.dispose()

    assert seeded(["admin-revoke-sessions", "--email", ADMIN]) == 0

    _, _, _, failed, locked = state(seeded.database_url, ADMIN)
    assert failed == 0 and locked is False


def test_the_commands_log_only_their_name_and_the_account(
    seeded: Cli, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="app.cli"):
        assert seeded(["admin-mfa-enroll", "--email", ADMIN], settings=with_key(seeded)) == 0
        secret = shown_secret(seeded)
        assert seeded(["admin-mfa-reset", "--email", ADMIN]) == 0

    assert "operator command=admin-mfa-enroll id=" in caplog.text
    assert not [v for v in (secret, TEST_MFA_KEY, ADMIN) if v in caplog.text]
