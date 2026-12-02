"""`DELETE /users/me/consent` (change `personal-data-erasure`, B2). Fictitious accounts only.

A withdrawal moves the accepted version aside, so that code which only compares `consent_version`
with the current one (the earlier release) also refuses the user.
"""

import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.models.user import UserRole
from tests.integration.helpers import (
    MakeUser,
    TestUser,
    bearer,
    insert_enrollment,
    insert_subject,
    login_token,
)
from tests.sql_support import count, run, scalar

CONSENT = "/api/v1/users/me/consent"
ME = "/api/v1/users/me"
CURRENT = "2026-10-v1"
OUTDATED = "2025-01-v0"
COLUMNS = "consent_version, consent_accepted_at, consent_withdrawn_at, consent_withdrawn_version"
Stored = tuple[str | None, datetime | None, datetime | None, str | None]


def stored(url: str, user_id: str) -> Stored:
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            statement = text(f"SELECT {COLUMNS} FROM users WHERE id = :id")  # noqa: S608 - constant
            row = conn.execute(statement, {"id": user_id}).one()
        return (row[0], row[1], row[2], row[3])
    finally:
        engine.dispose()


def accept(client: TestClient, headers: dict[str, str]) -> Any:
    response = client.post(CONSENT, json={"consent_version": CURRENT}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def consented(client: TestClient, user: TestUser) -> dict[str, str]:
    headers = bearer(login_token(client, user.email))
    accept(client, headers)
    return headers


def test_withdrawing_moves_the_version_aside_and_keeps_the_acceptance_time(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    headers = consented(client, user)
    accepted_at = stored(clean_db, user.id)[1]

    response = client.delete(CONSENT, headers=headers)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == user.id
    assert body["consent_version"] is None
    assert body["consent_accepted_at"] is not None
    assert body["consent_withdrawn_at"] is not None
    assert "consent_withdrawn_version" not in body
    version, still_accepted_at, withdrawn_at, withdrawn_version = stored(clean_db, user.id)
    assert (version, withdrawn_version) == (None, CURRENT)
    assert still_accepted_at == accepted_at
    assert withdrawn_at is not None and accepted_at is not None and withdrawn_at >= accepted_at


def test_the_profile_shows_the_withdrawal_and_never_the_withdrawn_version(
    client: TestClient, make_user: MakeUser
) -> None:
    headers = consented(client, make_user("ana@example.com"))
    client.delete(CONSENT, headers=headers)

    me = client.get(ME, headers=headers).json()

    assert set(me) == {
        "id",
        "name",
        "email",
        "role",
        "consent_version",
        "consent_accepted_at",
        "consent_withdrawn_at",
    }
    assert me["consent_version"] is None and me["consent_withdrawn_at"] is not None


def test_an_outdated_acceptance_is_the_one_stored_as_withdrawn(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    headers = consented(client, user)
    run(clean_db, "UPDATE users SET consent_version = :v WHERE id = :id", v=OUTDATED, id=user.id)

    assert client.delete(CONSENT, headers=headers).status_code == 200

    assert stored(clean_db, user.id)[3] == OUTDATED


def test_a_teacher_may_withdraw(client: TestClient, make_user: MakeUser) -> None:
    headers = consented(client, make_user("teacher@example.com", UserRole.TEACHER))

    assert client.delete(CONSENT, headers=headers).status_code == 200


def test_enrolments_and_conversations_are_kept(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    teacher = make_user("teacher@example.com", UserRole.TEACHER)
    student = make_user("ana@example.com")
    subject = insert_subject(clean_db, teacher.id)
    insert_enrollment(clean_db, subject, student.id)
    conversation = uuid.uuid4()
    run(
        clean_db,
        "INSERT INTO conversations (id, student_id, subject_id) VALUES (:c, :s, :sub)",
        c=conversation,
        s=student.id,
        sub=subject,
    )
    run(
        clean_db,
        "INSERT INTO messages (id, conversation_id, role, content) "
        "VALUES (:id, :c, 'user', 'una pregunta ficticia')",
        id=uuid.uuid4(),
        c=conversation,
    )
    headers = consented(client, student)

    assert client.delete(CONSENT, headers=headers).status_code == 200

    assert count(clean_db, "enrollments") == 1
    assert count(clean_db, "conversations") == 1
    assert count(clean_db, "messages") == 1


def test_withdrawing_twice_changes_nothing_the_second_time(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    headers = consented(client, user)
    client.delete(CONSENT, headers=headers)
    first = stored(clean_db, user.id)

    response = client.delete(CONSENT, headers=headers)

    assert response.status_code == 200
    assert stored(clean_db, user.id) == first


def test_withdrawing_without_ever_accepting_changes_nothing(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    headers = bearer(login_token(client, user.email))

    response = client.delete(CONSENT, headers=headers)

    assert response.status_code == 200
    assert response.json()["consent_withdrawn_at"] is None
    assert stored(clean_db, user.id) == (None, None, None, None)


def test_accepting_again_clears_the_withdrawal(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    headers = consented(client, user)
    first_accepted_at = stored(clean_db, user.id)[1]
    client.delete(CONSENT, headers=headers)

    body = accept(client, headers)

    assert body["consent_version"] == CURRENT and body["consent_withdrawn_at"] is None
    version, accepted_at, withdrawn_at, withdrawn_version = stored(clean_db, user.id)
    assert (version, withdrawn_at, withdrawn_version) == (CURRENT, None, None)
    assert accepted_at is not None and first_accepted_at is not None
    assert accepted_at > first_accepted_at


def test_without_a_valid_token_nothing_is_stored(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    user = make_user("ana@example.com")
    consented(client, user)
    before = stored(clean_db, user.id)

    for headers in ({}, bearer("not-a-token")):
        assert client.delete(CONSENT, headers=headers).status_code == 401

    assert stored(clean_db, user.id) == before


def test_one_users_withdrawal_leaves_the_others_untouched(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    ana, bea = make_user("ana@example.com"), make_user("bea@example.com")
    ana_headers = consented(client, ana)
    consented(client, bea)
    before = stored(clean_db, bea.id)

    # An identifier in the request is not read: only the token says whose consent it is.
    assert client.delete(f"{CONSENT}?user_id={bea.id}", headers=ana_headers).status_code == 200

    assert stored(clean_db, bea.id) == before
    assert stored(clean_db, ana.id)[0] is None


def test_a_refused_commit_is_an_error_stores_nothing_and_logs_no_withdrawal(
    client: TestClient,
    make_user: MakeUser,
    clean_db: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    user = make_user("ana@example.com")
    headers = consented(client, user)
    before = stored(clean_db, user.id)

    def refuse(session: Any) -> None:
        session.rollback()
        raise RuntimeError("the database refused the commit")

    monkeypatch.setattr("app.api.v1.endpoints.users.commit_or_rollback", refuse)
    with caplog.at_level(logging.INFO):
        response = client.delete(CONSENT, headers=headers)

    assert response.status_code == 500
    assert stored(clean_db, user.id) == before
    assert "consent withdrawn" not in caplog.text


def test_the_log_line_names_the_account_only(
    client: TestClient, make_user: MakeUser, caplog: pytest.LogCaptureFixture
) -> None:
    user = make_user("ana@example.com")
    headers = consented(client, user)

    with caplog.at_level(logging.INFO):
        client.delete(CONSENT, headers=headers)

    lines = [r.getMessage() for r in caplog.records if "consent withdrawn" in r.getMessage()]
    assert lines == [f"consent withdrawn id={user.id}"]
    assert user.email not in caplog.text and user.password not in caplog.text


# ------------------------------------------------------------- two sessions at once

WAITING_ON_USERS = (
    "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
    "AND wait_event_type = 'Lock' AND query ILIKE '%FROM users%'"
)


def _wait_for_a_blocked_request(url: str) -> None:
    for _ in range(750):
        if int(scalar(url, WAITING_ON_USERS)):  # type: ignore[call-overload]
            return
        run(url, "SELECT pg_sleep(0.02)")
    raise AssertionError("no request is waiting for the user row")


@pytest.mark.parametrize(
    ("other_change", "method", "expected"),
    [
        # An acceptance in progress commits first: the withdrawal must see it and move it aside.
        (
            "UPDATE users SET consent_version = '2026-10-v1', consent_accepted_at = now(), "
            "consent_withdrawn_at = NULL, consent_withdrawn_version = NULL WHERE id = :id",
            "delete",
            (None, "2026-10-v1"),
        ),
        # A withdrawal in progress commits first: the acceptance must win and clear it.
        (
            "UPDATE users SET consent_withdrawn_version = consent_version, consent_version = NULL, "
            "consent_withdrawn_at = now() WHERE id = :id",
            "post",
            ("2026-10-v1", None),
        ),
    ],
)
def test_two_consent_writes_never_mix(
    client: TestClient,
    make_user: MakeUser,
    clean_db: str,
    other_change: str,
    method: str,
    expected: tuple[str | None, str | None],
) -> None:
    user = make_user("ana@example.com")
    headers = bearer(login_token(client, user.email))
    if method == "post":
        accept(client, headers)  # there is something to withdraw
    engine = create_engine(clean_db)
    try:
        with engine.connect() as other, ThreadPoolExecutor(max_workers=1) as pool:
            other.execute(text(other_change), {"id": user.id})  # uncommitted, holds the row
            if method == "delete":
                request = pool.submit(client.delete, CONSENT, headers=headers)
            else:
                request = pool.submit(
                    client.post, CONSENT, json={"consent_version": CURRENT}, headers=headers
                )
            try:
                _wait_for_a_blocked_request(clean_db)
                assert not request.done()
            finally:
                other.commit()
            assert request.result(timeout=15).status_code == 200
    finally:
        engine.dispose()

    version, _, withdrawn_at, withdrawn_version = stored(clean_db, user.id)
    assert (version, withdrawn_version) == expected
    assert (withdrawn_at is None) == (withdrawn_version is None)
