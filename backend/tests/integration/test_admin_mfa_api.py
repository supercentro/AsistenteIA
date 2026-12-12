"""The second factor of administrators through the API (change `admin-security`, PR-2).

Password, then challenge, then a one-time code: only then a token, which carries `amr` and lives
for the administrator lifetime. Every failure is the same 401; failed codes are counted per account
in the database. Fictitious accounts and a fixed test key only.
"""

import logging
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core import mfa
from app.core.security import encode_challenge
from app.models.user import UserRole
from tests.constants import TEST_MFA_KEY
from tests.integration.helpers import (
    DEFAULT_PASSWORD,
    MakeUser,
    TestUser,
    bearer,
    build_app,
    build_settings,
)
from tests.sql_support import row, run, scalar
from tests.tokens import forge_token

LOGIN = "/api/v1/auth/login"
VERIFY = "/api/v1/auth/mfa/verify"
ME = "/api/v1/users/me"
SUBJECTS = "/api/v1/subjects"
KEY = TEST_MFA_KEY.encode()


def secret_of(user: TestUser, generation: int = 1) -> bytes:
    return mfa.derive_secret(KEY, uuid.UUID(user.id), generation)


def code_for(user: TestUser, offset: int = 0, generation: int = 1) -> str:
    return mfa.totp(secret_of(user, generation), mfa.time_step() + offset)


def wrong_code(user: TestUser) -> str:
    valid = {code_for(user, offset) for offset in (-1, 0, 1)}
    return next(f"{n:06d}" for n in range(1000000) if f"{n:06d}" not in valid)


def challenge_of(client: TestClient, user: TestUser) -> str:
    response = client.post(LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD})
    assert response.status_code == 200, response.text
    return str(response.json()["challenge"])


def verify(client: TestClient, challenge: str, code: str) -> Any:  # the response of the test client
    return client.post(VERIFY, json={"challenge": challenge, "code": code})


@pytest.fixture
def admin(make_user: MakeUser) -> TestUser:
    return make_user("admin@example.com", UserRole.ADMIN)


def state(url: str, user: TestUser) -> tuple[object, ...]:
    return row(
        url,
        "SELECT mfa_generation, mfa_last_step, mfa_failed_count, mfa_locked_until, token_version "
        "FROM users WHERE id = :id",
        id=user.id,
    )


# --- the two steps --------------------------------------------------------------------------------


def test_the_password_alone_gives_a_challenge_and_no_token(
    client: TestClient, admin: TestUser
) -> None:
    response = client.post(LOGIN, json={"email": admin.email, "password": DEFAULT_PASSWORD})
    body = response.json()

    assert response.status_code == 200
    assert body["mfa_required"] is True and body["expires_in"] == 300
    assert "access_token" not in body
    assert client.get(ME, headers=bearer(body["challenge"])).status_code == 401  # not a session


def test_both_factors_give_a_token_with_the_administrator_lifetime(
    client: TestClient, admin: TestUser
) -> None:
    response = verify(client, challenge_of(client, admin), code_for(admin))
    body = response.json()

    assert response.status_code == 200
    assert body["expires_in"] == 15 * 60
    claims = jwt.decode(body["access_token"], options={"verify_signature": False})
    assert claims["amr"] == ["pwd", "otp"] and claims["exp"] - claims["iat"] == 15 * 60
    me = client.get(ME, headers=bearer(body["access_token"]))
    assert me.status_code == 200 and me.json()["role"] == "admin"


def test_teachers_and_students_are_unchanged(client: TestClient, make_user: MakeUser) -> None:
    for role in (UserRole.TEACHER, UserRole.STUDENT):
        user = make_user(f"{role.value}@example.com", role)
        body = client.post(LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD}).json()

        assert body["expires_in"] == 60 * 60 and "challenge" not in body
        claims = jwt.decode(body["access_token"], options={"verify_signature": False})
        assert "amr" not in claims


# --- every failure is the same ----------------------------------------------------------------


def test_every_failure_has_the_same_status_and_body(
    client: TestClient, make_user: MakeUser, admin: TestUser, clean_db: str
) -> None:
    unenrolled = make_user("plain@example.com", UserRole.ADMIN, enrolled=False)
    disabled = make_user("off@example.com", UserRole.ADMIN)
    run(clean_db, "UPDATE users SET disabled_at = now() WHERE id = :id", id=disabled.id)
    good = challenge_of(client, admin)
    cases = [
        client.post(LOGIN, json={"email": admin.email, "password": "wrong-password-123"}),
        client.post(LOGIN, json={"email": "ghost@example.com", "password": DEFAULT_PASSWORD}),
        client.post(LOGIN, json={"email": disabled.email, "password": DEFAULT_PASSWORD}),
        client.post(LOGIN, json={"email": unenrolled.email, "password": DEFAULT_PASSWORD}),
        verify(client, good, wrong_code(admin)),
        verify(client, "not-a-jwt", code_for(admin)),
        verify(client, good, "12345"),
        verify(client, good, "abcdef"),
    ]

    assert {r.status_code for r in cases} == {401}
    assert len({r.text for r in cases}) == 1


def test_an_unenrolled_administrator_gets_neither_a_token_nor_a_challenge(
    client: TestClient, make_user: MakeUser
) -> None:
    plain = make_user("plain@example.com", UserRole.ADMIN, enrolled=False)

    response = client.post(LOGIN, json={"email": plain.email, "password": DEFAULT_PASSWORD})

    assert response.status_code == 401
    assert "challenge" not in response.text and "access_token" not in response.text


def test_without_a_master_key_no_administrator_can_sign_in(clean_db: str, admin: TestUser) -> None:
    with TestClient(build_app(clean_db, mfa_master_key=None)) as client:
        response = client.post(LOGIN, json={"email": admin.email, "password": DEFAULT_PASSWORD})

    assert response.status_code == 401 and "challenge" not in response.text


def test_a_challenge_is_not_an_access_token_to_verify_and_an_access_token_is_not_a_challenge(
    client: TestClient, make_user: MakeUser, admin: TestUser
) -> None:
    teacher = make_user("t@example.com", UserRole.TEACHER)
    teacher_token = client.post(
        LOGIN, json={"email": teacher.email, "password": DEFAULT_PASSWORD}
    ).json()["access_token"]
    admin_token = forge_token(
        build_settings("postgresql+psycopg://u:Passw0rd-long-enough-1@localhost/x_test"),
        admin.id,
        amr=["pwd", "otp"],
    )

    for stolen in (teacher_token, admin_token):
        assert verify(client, stolen, code_for(admin)).status_code == 401


def test_an_expired_challenge_is_refused(client: TestClient, admin: TestUser) -> None:
    settings = build_settings("postgresql+psycopg://u:Passw0rd-long-enough-1@localhost/x_test")
    old = encode_challenge(
        uuid.UUID(admin.id), 0, settings, now=datetime.now(UTC) - timedelta(seconds=301)
    )

    assert verify(client, old, code_for(admin)).status_code == 401


def test_a_challenge_does_not_survive_a_revocation(
    client: TestClient, admin: TestUser, clean_db: str
) -> None:
    challenge = challenge_of(client, admin)
    run(clean_db, "UPDATE users SET token_version = token_version + 1 WHERE id = :id", id=admin.id)

    assert verify(client, challenge, code_for(admin)).status_code == 401


def test_an_administrator_token_without_the_second_factor_is_refused_everywhere(
    client: TestClient, admin: TestUser, make_user: MakeUser
) -> None:
    """Review of PR-1 (Q-1): a token of before this change has no `amr`; with a valid `tv` it is
    still 401 for an administrator, so PR-1 tokens do not survive the deployment."""
    settings = build_settings("postgresql+psycopg://u:Passw0rd-long-enough-1@localhost/x_test")
    legacy = forge_token(settings, admin.id, tv=0)
    only_password = forge_token(settings, admin.id, tv=0, amr=["pwd"])
    complete = forge_token(settings, admin.id, tv=0, amr=["pwd", "otp"])
    teacher = make_user("t@example.com", UserRole.TEACHER)

    assert client.get(ME, headers=bearer(legacy)).status_code == 401
    assert client.get(ME, headers=bearer(only_password)).status_code == 401
    assert client.get(ME, headers=bearer(complete)).status_code == 200
    # Teachers never needed it.
    assert client.get(ME, headers=bearer(forge_token(settings, teacher.id))).status_code == 200


def test_an_administrator_still_gets_403_on_course_data_after_both_factors(
    client: TestClient, admin: TestUser
) -> None:
    token = verify(client, challenge_of(client, admin), code_for(admin)).json()["access_token"]

    assert client.get(SUBJECTS, headers=bearer(token)).status_code == 403


# --- replay and lock --------------------------------------------------------------------------


def test_a_code_is_accepted_once(client: TestClient, admin: TestUser, clean_db: str) -> None:
    code = code_for(admin)

    first = verify(client, challenge_of(client, admin), code)
    again = verify(client, challenge_of(client, admin), code)
    older = verify(client, challenge_of(client, admin), code_for(admin, -1))

    assert first.status_code == 200
    assert again.status_code == 401 and older.status_code == 401
    assert state(clean_db, admin)[2] == 2  # both refusals were counted


def test_a_code_of_another_account_does_not_work(
    client: TestClient, admin: TestUser, make_user: MakeUser
) -> None:
    second = make_user("second@example.com", UserRole.ADMIN)

    assert verify(client, challenge_of(client, admin), code_for(second)).status_code == 401


def test_a_correct_code_resets_the_counter(
    client: TestClient, admin: TestUser, clean_db: str
) -> None:
    for _ in range(3):
        verify(client, challenge_of(client, admin), wrong_code(admin))
    assert state(clean_db, admin)[2] == 3

    assert verify(client, challenge_of(client, admin), code_for(admin)).status_code == 200
    assert state(clean_db, admin)[2] == 0


def test_the_account_is_locked_after_the_limit_even_for_the_correct_code(
    client: TestClient, admin: TestUser, clean_db: str
) -> None:
    for _ in range(5):
        assert verify(client, challenge_of(client, admin), wrong_code(admin)).status_code == 401

    locked = verify(client, challenge_of(client, admin), code_for(admin))

    assert locked.status_code == 401
    assert state(clean_db, admin)[3] is not None  # locked_until set


def test_a_locked_account_does_not_compute_the_code_at_all(
    client: TestClient, admin: TestUser, clean_db: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    for _ in range(5):
        verify(client, challenge_of(client, admin), wrong_code(admin))
    calls: list[str] = []
    real = mfa.matching_step

    def spy(secret: bytes, code: str, now: datetime | None = None) -> int | None:
        calls.append(code)
        return real(secret, code, now)

    monkeypatch.setattr("app.services.auth_service.matching_step", spy)

    refused = verify(client, challenge_of(client, admin), code_for(admin))

    assert refused.status_code == 401
    assert calls == []  # refused before the code is computed (the SQL guard is the second line)


def test_the_lock_belongs_to_the_account_and_survives_a_restart(
    clean_db: str, make_user: MakeUser, admin: TestUser
) -> None:
    other = make_user("other@example.com", UserRole.ADMIN)
    with TestClient(build_app(clean_db)) as first_process:
        for _ in range(5):
            verify(first_process, challenge_of(first_process, admin), wrong_code(admin))

    with TestClient(build_app(clean_db)) as restarted:  # a new process: no memory of the failures
        assert verify(restarted, challenge_of(restarted, admin), code_for(admin)).status_code == 401
        assert verify(restarted, challenge_of(restarted, other), code_for(other)).status_code == 200


def test_the_lock_ends_and_the_account_signs_in_again(
    client: TestClient, admin: TestUser, clean_db: str
) -> None:
    for _ in range(5):
        verify(client, challenge_of(client, admin), wrong_code(admin))
    run(
        clean_db,
        "UPDATE users SET mfa_locked_until = now() - interval '1 second' WHERE id = :id",
        id=admin.id,
    )

    assert verify(client, challenge_of(client, admin), code_for(admin)).status_code == 200


def test_concurrent_wrong_codes_never_lose_a_count_nor_fail_with_a_server_error(
    clean_db: str, admin: TestUser
) -> None:
    with TestClient(build_app(clean_db, mfa_max_failures=20)) as client:
        challenge = challenge_of(client, admin)
        with ThreadPoolExecutor(8) as pool:
            codes = list(
                pool.map(
                    lambda _: verify(client, challenge, wrong_code(admin)).status_code, range(8)
                )
            )

    assert set(codes) == {401}
    assert state(clean_db, admin)[2] == 8


def test_one_code_sent_at_once_to_two_processes_is_accepted_once(
    clean_db: str, admin: TestUser
) -> None:
    code = code_for(admin)
    barrier = threading.Barrier(2)

    def attempt() -> int:
        with TestClient(build_app(clean_db)) as process:  # each one has its own pool and state
            challenge = challenge_of(process, admin)
            barrier.wait(timeout=30)
            return int(verify(process, challenge, code).status_code)

    with ThreadPoolExecutor(2) as pool:
        results = sorted(pool.map(lambda _: attempt(), range(2)))

    assert results == [200, 401]


# --- no trace ---------------------------------------------------------------------------


def test_nothing_secret_reaches_the_logs_or_the_database(
    client: TestClient, admin: TestUser, clean_db: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    challenge = challenge_of(client, admin)
    good = code_for(admin)
    verify(client, challenge, wrong_code(admin))
    token = verify(client, challenge, good).json()["access_token"]
    verify(client, challenge, good)

    forbidden = [
        challenge,
        token,
        good,
        TEST_MFA_KEY,
        mfa.base32_secret(secret_of(admin)),
        DEFAULT_PASSWORD,
        admin.email,
    ]
    assert not [value for value in forbidden if value in caplog.text]
    stored = scalar(
        clean_db, "SELECT row_to_json(u)::text FROM users u WHERE id = :id", id=admin.id
    )
    assert isinstance(stored, str)
    assert mfa.base32_secret(secret_of(admin)) not in stored and good not in stored


def test_the_api_has_no_operation_that_reads_or_changes_a_factor(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert [p for p in paths if "mfa" in p] == ["/api/v1/auth/mfa/verify"]
    assert list(paths["/api/v1/auth/mfa/verify"]) == ["post"]
