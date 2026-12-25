"""Which roles each route admits, and what an administrator reaches (change `admin-role`).

`ROUTES` is the declaration of the access model: a route of the API that is not listed fails the
first test, so a new route cannot ship without saying which roles it admits.
"""

import uuid
from collections.abc import Iterator, Sequence
from typing import Any

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.models.user import UserRole
from tests.integration.helpers import (
    DEFAULT_PASSWORD,
    MakeUser,
    TestUser,
    bearer,
    build_app,
    build_settings,
    insert_subject,
    login_token,
)
from tests.sql_support import run
from tests.tokens import forge_token

API = "/api/v1"
ADMIN = frozenset({UserRole.ADMIN})
TEACHER = frozenset({UserRole.TEACHER})
STUDENT = frozenset({UserRole.STUDENT})
COURSE = TEACHER | STUDENT
OWN_ACCOUNT = frozenset(UserRole)
PUBLIC: frozenset[UserRole] = frozenset()

SUBJECT = "/subjects/{subject_id}"
ROUTES: dict[tuple[str, str], frozenset[UserRole]] = {
    ("GET", "/health"): PUBLIC,
    ("POST", "/auth/register"): PUBLIC,
    ("POST", "/auth/login"): PUBLIC,
    ("POST", "/auth/mfa/verify"): PUBLIC,
    ("POST", "/auth/logout"): OWN_ACCOUNT,
    ("GET", "/users/me"): OWN_ACCOUNT,
    ("POST", "/users/me/consent"): OWN_ACCOUNT,
    ("DELETE", "/users/me/consent"): OWN_ACCOUNT,
    ("DELETE", "/users/me"): OWN_ACCOUNT,
    ("DELETE", "/users/me/conversations"): STUDENT,
    ("DELETE", "/users/me/preferences"): STUDENT,
    ("GET", "/subjects"): COURSE,
    ("POST", "/subjects"): TEACHER,
    ("GET", SUBJECT): COURSE,
    ("DELETE", SUBJECT): TEACHER,
    ("POST", SUBJECT + "/documents"): TEACHER,
    ("GET", SUBJECT + "/documents"): TEACHER,
    ("DELETE", SUBJECT + "/documents/{document_id}"): TEACHER,
    ("GET", SUBJECT + "/enrollments"): TEACHER,
    ("POST", SUBJECT + "/enrollments"): TEACHER,
    ("DELETE", SUBJECT + "/enrollments/{student_id}"): TEACHER,
    ("GET", SUBJECT + "/activity"): TEACHER,
    ("GET", SUBJECT + "/activity/topics"): TEACHER,
    ("GET", SUBJECT + "/activity/signals"): TEACHER,
    ("GET", SUBJECT + "/documents/{document_id}/topics"): TEACHER,
    ("PUT", SUBJECT + "/documents/{document_id}/topics"): TEACHER,
    ("POST", SUBJECT + "/documents/{document_id}/practice-questions"): TEACHER,
    ("GET", SUBJECT + "/documents/{document_id}/practice-questions"): TEACHER,
    ("PUT", SUBJECT + "/practice-questions/{question_id}"): TEACHER,
    ("DELETE", SUBJECT + "/practice-questions/{question_id}"): TEACHER,
    ("POST", SUBJECT + "/practice-questions/{question_id}/publish"): TEACHER,
    ("POST", SUBJECT + "/practice-questions/{question_id}/unpublish"): TEACHER,
    ("GET", SUBJECT + "/practice"): STUDENT,
    ("GET", SUBJECT + "/practice/{document_id}"): STUDENT,
    ("POST", SUBJECT + "/practice/{document_id}/attempts"): STUDENT,
    ("GET", SUBJECT + "/practice-history"): STUDENT,
    ("GET", SUBJECT + "/practice-history/{attempt_id}"): STUDENT,
    ("GET", SUBJECT + "/practice-progress"): STUDENT,
    ("GET", SUBJECT + "/practice-evolution/{document_id}"): STUDENT,
    ("GET", "/users/me/practice-overview"): STUDENT,
    ("GET", SUBJECT + "/practice-recommendations"): STUDENT,
    ("DELETE", SUBJECT + "/practice-history/{attempt_id}"): STUDENT,
    ("DELETE", SUBJECT + "/practice-history"): STUDENT,
    ("DELETE", "/users/me/practice-history"): STUDENT,
    ("GET", SUBJECT + "/preferences"): STUDENT,
    ("PUT", SUBJECT + "/preferences"): STUDENT,
    ("DELETE", SUBJECT + "/preferences"): STUDENT,
    ("POST", "/chat"): STUDENT,
    ("GET", "/conversations"): STUDENT,
    ("GET", "/conversations/{conversation_id}/messages"): STUDENT,
    ("DELETE", "/conversations/{conversation_id}"): STUDENT,
    ("GET", "/admin/llm-usage"): ADMIN,
    ("GET", "/admin/rag-quality/runs"): ADMIN,
    ("GET", "/admin/rag-quality/runs/{run_id}"): ADMIN,
    ("GET", "/admin/rag-quality/comparison"): ADMIN,
}
GUARDED = sorted(key for key, roles in ROUTES.items() if roles)
SWITCHES = (
    "teacher_activity_enabled",
    "teacher_topics_enabled",
    "teacher_signals_enabled",
    "student_preferences_enabled",
    "llm_usage_dashboard_enabled",
    "ai_quality_dashboard_enabled",
    "practice_questions_enabled",
    "student_practice_enabled",
    "practice_history_enabled",
    "learning_progress_enabled",
    "adaptive_recommendations_enabled",
)


@pytest.fixture(params=[False, True], ids=["switches-off", "switches-on"])
def api(request: pytest.FixtureRequest, clean_db: str) -> Iterator[TestClient]:
    app = build_app(clean_db, **dict.fromkeys(SWITCHES, request.param))
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def call(client: TestClient, method: str, path: str, token: str | None, subject: str) -> Any:
    url = API + path.format(
        subject_id=subject,
        document_id=uuid.uuid4(),
        student_id=uuid.uuid4(),
        conversation_id=uuid.uuid4(),
        question_id=uuid.uuid4(),
        attempt_id=uuid.uuid4(),
        run_id="0" * 16,
    )
    headers = bearer(token) if token else {}
    body: dict[str, Any] | None = {} if method in {"POST", "PUT"} else None
    return client.request(method, url, headers=headers, json=body)


def users(make_user: MakeUser) -> dict[UserRole, TestUser]:
    return {role: make_user(f"{role.value}@example.com", role) for role in UserRole}


def leaf_routes(routes: Sequence[object]) -> Iterator[object]:
    """Every route, mount or websocket, also those of the included routers."""
    for route in routes:
        if nested := getattr(route, "original_router", None):
            yield from leaf_routes(nested.routes)
        else:
            yield route


def test_every_route_declares_the_roles_it_admits(clean_db: str) -> None:
    app = build_app(clean_db)
    served = {
        (method.upper(), path.removeprefix(API))
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    }
    leaves = list(leaf_routes(app.routes))
    mounted = [route for route in leaves if isinstance(route, APIRoute)]
    others = {getattr(route, "path", None) for route in leaves if not isinstance(route, APIRoute)}

    assert served == set(ROUTES)
    # Only the framework's own documentation is outside the declaration: no mount, no websocket.
    assert others <= {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
    # What needs no session is pinned, so a new route cannot be declared public unnoticed.
    assert {key for key, roles in ROUTES.items() if not roles} == {
        ("GET", "/health"),
        ("POST", "/auth/register"),
        ("POST", "/auth/login"),
        ("POST", "/auth/mfa/verify"),
    }
    # The document above lists the declared routes; none may be hidden from it.
    assert all(route.include_in_schema for route in mounted)
    assert sum(len(route.methods or ()) for route in mounted) == len(ROUTES)


@pytest.mark.parametrize(("method", "path"), GUARDED)
def test_each_route_admits_exactly_its_roles(
    api: TestClient, make_user: MakeUser, clean_db: str, method: str, path: str
) -> None:
    people = users(make_user)
    subject = insert_subject(clean_db, people[UserRole.TEACHER].id)
    tokens = {role: login_token(api, user.email) for role, user in people.items()}

    assert call(api, method, path, None, subject).status_code == 401
    if UserRole.ADMIN not in ROUTES[(method, path)]:
        # A subject that does not exist gets the same refusal: existence is not revealed.
        missing = call(api, method, path, tokens[UserRole.ADMIN], str(uuid.uuid4()))
        assert missing.status_code == 403 and missing.json()["code"] == "FORBIDDEN"
    # The administrator first: what is allowed to others can delete the data of the test.
    for role in (UserRole.ADMIN, UserRole.STUDENT, UserRole.TEACHER):
        response = call(api, method, path, tokens[role], subject)
        body = response.json() if response.content else {}
        refused = response.status_code == 403 and body.get("code") == "FORBIDDEN"
        assert response.status_code < 500, (role, response.text)
        assert response.status_code != 401, (role, response.text)
        assert refused is (role not in ROUTES[(method, path)]), (role, response.text)


def test_an_administrator_gets_the_same_refusal_for_a_subject_that_does_not_exist(
    api: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    people = users(make_user)
    subject = insert_subject(clean_db, people[UserRole.TEACHER].id)
    token = login_token(api, people[UserRole.ADMIN].email)

    existing = api.get(f"{API}/subjects/{subject}", headers=bearer(token))
    missing = api.get(f"{API}/subjects/{uuid.uuid4()}", headers=bearer(token))

    assert existing.status_code == missing.status_code == 403
    assert existing.json() == missing.json()


def test_an_administrator_manages_only_its_own_account(
    client: TestClient, make_user: MakeUser
) -> None:
    people = users(make_user)
    admin = people[UserRole.ADMIN]
    token = login_token(client, admin.email)

    me = client.get(f"{API}/users/me", headers=bearer(token))
    assert me.status_code == 200
    assert me.json()["role"] == "admin" and me.json()["email"] == admin.email
    accepted = client.post(
        f"{API}/users/me/consent", headers=bearer(token), json={"consent_version": "2026-12-v3"}
    )
    assert accepted.status_code == 200
    assert client.delete(f"{API}/users/me/consent", headers=bearer(token)).status_code == 200
    wrong = client.request(
        "DELETE", f"{API}/users/me", headers=bearer(token), json={"password": "wrong-password"}
    )
    assert wrong.status_code == 403 and wrong.json()["code"] != "FORBIDDEN"
    done = client.request(
        "DELETE", f"{API}/users/me", headers=bearer(token), json={"password": DEFAULT_PASSWORD}
    )
    assert done.status_code == 204
    assert client.get(f"{API}/users/me", headers=bearer(token)).status_code == 401
    for role in (UserRole.TEACHER, UserRole.STUDENT):
        login_token(client, people[role].email)  # the others are untouched


def test_registration_cannot_create_an_administrator(client: TestClient) -> None:
    created = client.post(
        f"{API}/auth/register",
        json={
            "name": "Eve",
            "email": "eve@example.com",
            "password": DEFAULT_PASSWORD,
            "role": "admin",
        },
    )

    assert created.status_code == 201 and created.json()["role"] == "student"


def test_a_role_claim_in_the_token_is_ignored(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    student = make_user("s@example.com", UserRole.STUDENT)
    forged = forge_token(build_settings(clean_db), student.id, role="admin")

    me = client.get(f"{API}/users/me", headers=bearer(forged))

    assert me.json()["role"] == "student"
    assert client.get(f"{API}/subjects", headers=bearer(forged)).status_code == 200


def test_an_administrator_cannot_be_enrolled(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    teacher = make_user("t@example.com", UserRole.TEACHER)
    admin = make_user("a@example.com", UserRole.ADMIN)
    subject = insert_subject(clean_db, teacher.id)
    headers = bearer(login_token(client, teacher.email))
    url = f"{API}/subjects/{subject}/enrollments"

    as_admin = client.post(url, headers=headers, json={"student_email": admin.email})
    as_unknown = client.post(url, headers=headers, json={"student_email": "no@example.com"})

    assert as_admin.status_code == as_unknown.status_code >= 400
    assert as_admin.json() == as_unknown.json()
    assert client.get(url, headers=headers).json() == []


@pytest.mark.parametrize(("method", "path"), GUARDED)
def test_a_revoked_or_disabled_account_is_refused_on_every_guarded_route(
    clean_db: str, make_user: MakeUser, method: str, path: str
) -> None:
    """Change `admin-security` (task 2.1): revocation and disabling hold on every route that needs
    a session, the upload route included, not only on two of them. The 401 comes before any role,
    consent or body check, so one account of any role is enough."""
    stale = make_user("stale@example.com", UserRole.TEACHER)
    gone = make_user("gone@example.com", UserRole.STUDENT)
    run(clean_db, "UPDATE users SET token_version = 2 WHERE id = :id", id=stale.id)
    run(clean_db, "UPDATE users SET disabled_at = now() WHERE id = :id", id=gone.id)
    settings = build_settings(clean_db)
    with TestClient(build_app(clean_db), raise_server_exceptions=False) as client:
        for user, version in ((stale, 1), (stale, 3), (gone, 0)):
            token = forge_token(settings, user.id, tv=version)
            response = call(client, method, path, token, str(uuid.uuid4()))
            assert response.status_code == 401, (user.email, version, response.text)
