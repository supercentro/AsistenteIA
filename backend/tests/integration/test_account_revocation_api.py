"""Revocation, logout and disabled accounts through the API (change `admin-security`, PR-1).

A token carries the version of the account (`tv`); the request path compares it with the row it
already loads, so a logout, a reset or a disabling takes effect on the next request in every
process. Fictitious accounts only.
"""

import logging
from concurrent.futures import ThreadPoolExecutor

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.models.user import UserRole
from tests.integration.helpers import (
    DEFAULT_PASSWORD,
    MakeUser,
    TestUser,
    bearer,
    build_settings,
    login_token,
)
from tests.sql_support import run, scalar
from tests.tokens import forge_token

LOGIN = "/api/v1/auth/login"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/users/me"
GENERIC = {"INVALID_CREDENTIALS": "Invalid email or password"}


def version_of(url: str, user: TestUser) -> int:
    value = scalar(url, "SELECT token_version FROM users WHERE id = :id", id=user.id)
    assert isinstance(value, int)
    return value


def claims(token: str) -> dict[str, object]:
    return jwt.decode(token, options={"verify_signature": False})


@pytest.fixture
def settings(clean_db: str) -> Settings:
    return build_settings(clean_db)


def test_a_token_carries_the_version_of_its_account(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    run(clean_db, "UPDATE users SET token_version = 4 WHERE id = :id", id=user.id)

    token = login_token(client, user.email)

    assert claims(token)["tv"] == 4
    assert client.get(ME, headers=bearer(token)).status_code == 200


def test_logout_revokes_the_token_and_a_second_logout_is_refused(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    token = login_token(client, user.email)

    first = client.post(LOGOUT, headers=bearer(token))
    again = client.get(ME, headers=bearer(token))
    second = client.post(LOGOUT, headers=bearer(token))

    assert first.status_code == 204 and first.content == b""
    assert again.status_code == 401 and again.json()["code"] == "UNAUTHORIZED"
    assert again.headers["www-authenticate"] == "Bearer"
    assert second.status_code == 401
    assert version_of(clean_db, user) == 1  # the refused second call changed nothing


def test_a_logout_refuses_every_token_of_the_account(
    client: TestClient, make_user: MakeUser
) -> None:
    user = make_user("ana@example.com")
    one, two = login_token(client, user.email), login_token(client, user.email)

    assert client.post(LOGOUT, headers=bearer(one)).status_code == 204

    assert client.get(ME, headers=bearer(two)).status_code == 401


def test_other_accounts_keep_working_and_a_new_sign_in_is_accepted(
    client: TestClient, make_user: MakeUser
) -> None:
    ana, ben = make_user("ana@example.com"), make_user("ben@example.com")
    ana_token, ben_token = login_token(client, ana.email), login_token(client, ben.email)

    assert client.post(LOGOUT, headers=bearer(ana_token)).status_code == 204

    assert client.get(ME, headers=bearer(ben_token)).status_code == 200
    fresh = login_token(client, ana.email)
    assert client.get(ME, headers=bearer(fresh)).status_code == 200


@pytest.mark.parametrize("role", list(UserRole))
def test_every_role_signs_in_uses_the_api_and_signs_out(
    client: TestClient, make_user: MakeUser, role: UserRole
) -> None:
    user = make_user(f"{role.value}@example.com", role)
    token = login_token(client, user.email)

    assert client.get(ME, headers=bearer(token)).status_code == 200
    assert client.post(LOGOUT, headers=bearer(token)).status_code == 204
    assert client.get(ME, headers=bearer(token)).status_code == 401


def test_logout_without_a_valid_token_changes_nothing(
    client: TestClient, make_user: MakeUser, clean_db: str, settings: Settings
) -> None:
    user = make_user("ana@example.com")
    expired = forge_token(settings, user.id, minutes_valid=-5, tv=0)

    for headers in ({}, bearer(expired), bearer("not.a.jwt"), {"Authorization": "Basic abc"}):
        assert client.post(LOGOUT, headers=headers).status_code == 401

    assert version_of(clean_db, user) == 0


def test_a_token_issued_before_the_change_lasts_until_the_first_revocation(
    client: TestClient, make_user: MakeUser, settings: Settings
) -> None:
    user = make_user("ana@example.com")
    old = forge_token(settings, user.id, drop=("tv",))  # what the release before this one issued

    assert client.get(ME, headers=bearer(old)).status_code == 200
    assert client.post(LOGOUT, headers=bearer(old)).status_code == 204
    assert client.get(ME, headers=bearer(old)).status_code == 401


def test_a_stale_or_future_version_is_refused(
    client: TestClient, make_user: MakeUser, clean_db: str, settings: Settings
) -> None:
    user = make_user("ana@example.com")
    run(clean_db, "UPDATE users SET token_version = 3 WHERE id = :id", id=user.id)

    for version, expected in ((3, 200), (2, 401), (4, 401), (0, 401), (2**200, 401)):
        token = forge_token(settings, user.id, tv=version)
        assert client.get(ME, headers=bearer(token)).status_code == expected, version


@pytest.mark.parametrize("bad", [True, 1.0, "1", None, [1], -1, 2**200])
def test_a_malformed_version_is_a_401_never_a_server_error(
    client: TestClient, make_user: MakeUser, settings: Settings, bad: object
) -> None:
    user = make_user("ana@example.com")

    response = client.get(ME, headers=bearer(forge_token(settings, user.id, tv=bad)))

    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


def test_a_disabled_account_is_refused_at_login_and_by_its_tokens(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    token = login_token(client, user.email)
    run(clean_db, "UPDATE users SET disabled_at = now() WHERE id = :id", id=user.id)

    blocked = client.post(LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD})
    wrong = client.post(LOGIN, json={"email": user.email, "password": "wrong-password-123"})
    unknown = client.post(LOGIN, json={"email": "ghost@example.com", "password": DEFAULT_PASSWORD})

    assert blocked.status_code == wrong.status_code == unknown.status_code == 401
    assert blocked.json() == wrong.json() == unknown.json()
    assert client.get(ME, headers=bearer(token)).status_code == 401
    assert client.post(LOGOUT, headers=bearer(token)).status_code == 401


def test_enabling_an_account_lets_it_sign_in_again(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    run(clean_db, "UPDATE users SET disabled_at = now() WHERE id = :id", id=user.id)
    run(clean_db, "UPDATE users SET disabled_at = NULL WHERE id = :id", id=user.id)

    assert client.get(ME, headers=bearer(login_token(client, user.email))).status_code == 200


def test_concurrent_logouts_never_fail_with_a_server_error(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    token = login_token(client, user.email)

    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(
            pool.map(lambda _: client.post(LOGOUT, headers=bearer(token)).status_code, range(8))
        )

    assert set(codes) <= {204, 401} and 204 in codes
    # Every logout that was accepted moved the version by exactly one: no increment is lost.
    assert version_of(clean_db, user) == codes.count(204)
    assert client.get(ME, headers=bearer(token)).status_code == 401


def test_revocation_leaves_no_token_password_or_email_in_logs(
    client: TestClient,
    make_user: MakeUser,
    clean_db: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    user = make_user("logs.person@example.com")
    token = login_token(client, user.email)
    with caplog.at_level(logging.DEBUG):
        client.post(LOGOUT, headers=bearer(token))
        client.get(ME, headers=bearer(token))
        client.post(LOGOUT, headers=bearer(token))
        run(clean_db, "UPDATE users SET disabled_at = now() WHERE id = :id", id=user.id)
        client.post(LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD})

    for forbidden in (token, DEFAULT_PASSWORD, user.email, "$argon2"):
        assert forbidden not in caplog.text
