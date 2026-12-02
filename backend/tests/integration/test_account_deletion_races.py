"""`DELETE /users/me` against concurrent activity (change `personal-data-erasure`).

Every race ends in a documented answer, never an unexpected failure, and leaves no row that refers
to the deleted account. Real PostgreSQL, real chunks and real foreign keys.
"""

import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.errors import UnauthorizedError
from app.models.subject import Subject
from app.models.user import UserRole
from app.repositories.subject_repository import SubjectRepository
from app.services.rag_service import RAGService
from tests.integration.helpers import MakeUser, bearer, login_token
from tests.integration.test_account_deletion import (
    CONSENT,
    CURRENT,
    ME,
    Scene,
    delete_me,
    exists,
    signed_in,
    with_password,
)
from tests.integration.test_chat_phases import (
    World,
    _ask,
    _install,
    _probe,
    token,
    world,
)
from tests.sql_support import count, run, scalar

__all__ = ["token", "world"]  # fixtures shared with the chat phase tests

SUBJECTS = "/api/v1/subjects"


def blocked_on(url: str, fragment: str) -> Callable[[], None]:
    """A waiter that returns once a request is waiting for a lock in a statement with `fragment`."""
    query = (
        "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
        "AND wait_event_type = 'Lock' AND query ILIKE :fragment"
    )

    def wait() -> None:
        for _ in range(750):
            if int(scalar(url, query, fragment=f"%{fragment}%")):  # type: ignore[call-overload]
                return
            run(url, "SELECT pg_sleep(0.02)")
        raise AssertionError(f"no request is waiting in {fragment!r}")

    return wait


def hold_the_deletion_of(url: str, user_id: str) -> Any:
    """A connection that has deleted the account and not committed yet (the deletion in flight)."""
    engine = create_engine(url)
    connection = engine.connect()
    connection.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id})
    return engine, connection


def with_a_deletion_in_flight(
    url: str, user_id: str, request: Callable[[], Any], waiting_in: str
) -> Any:
    """Run `request` while the deletion is uncommitted, commit the deletion, return the answer."""
    engine, connection = hold_the_deletion_of(url, user_id)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(request)
            try:
                blocked_on(url, waiting_in)()
                assert not future.done()
            finally:
                connection.commit()
            return future.result(timeout=20)
    finally:
        connection.close()
        engine.dispose()


@pytest.fixture
def scene(clean_db: str, make_user: MakeUser) -> Scene:
    return Scene(clean_db, make_user)


# ---- consent ------------------------------------------------------------------------------------


@pytest.mark.parametrize("method", ["accept", "withdraw"])
def test_a_consent_write_that_meets_a_deletion_is_401_not_an_error(
    client: TestClient, scene: Scene, clean_db: str, method: str
) -> None:
    headers = signed_in(client, scene.ana)
    if method == "withdraw":
        client.post(CONSENT, json={"consent_version": CURRENT}, headers=headers)

    def request() -> Any:
        if method == "accept":
            return client.post(CONSENT, json={"consent_version": CURRENT}, headers=headers)
        return client.delete(CONSENT, headers=headers)

    response = with_a_deletion_in_flight(clean_db, scene.ana.id, request, "FROM users")

    assert response.status_code == 401, response.text
    assert not exists(clean_db, scene.ana.id)


def test_a_deletion_waits_for_a_consent_write_in_progress_and_then_removes_the_account(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    headers = signed_in(client, scene.ana)
    engine = create_engine(clean_db)
    try:
        with engine.connect() as other, ThreadPoolExecutor(max_workers=1) as pool:
            other.execute(
                text("UPDATE users SET consent_version = :v WHERE id = :id"),
                {"v": CURRENT, "id": scene.ana.id},
            )
            request = pool.submit(delete_me, client, headers, with_password())
            try:
                blocked_on(clean_db, "DELETE FROM users")()
                assert not request.done()
            finally:
                other.commit()
            assert request.result(timeout=20).status_code == 204
    finally:
        engine.dispose()

    assert not exists(clean_db, scene.ana.id)
    assert count(clean_db, "conversations", "student_id = :id", id=scene.ana.id) == 0


# ---- subjects and enrolments --------------------------------------------------------------------


def test_creating_a_subject_for_an_account_that_no_longer_exists_is_401(
    clean_db: str, db_session: Any
) -> None:
    repository = SubjectRepository(db_session)

    with pytest.raises(UnauthorizedError):
        repository.add(Subject(name="Orphan", description=None, teacher_id=uuid.uuid4()))

    db_session.rollback()
    assert count(clean_db, "subjects") == 0


def test_a_subject_created_while_the_teacher_is_being_deleted_is_answered_as_unauthenticated(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    teacher = make_user("lonely@example.com", UserRole.TEACHER)
    headers = bearer(login_token(client, teacher.email))

    response = with_a_deletion_in_flight(
        clean_db,
        teacher.id,
        lambda: client.post(SUBJECTS, json={"name": "Late subject"}, headers=headers),
        "INSERT INTO subjects",
    )

    assert response.status_code == 401, response.text
    assert count(clean_db, "subjects") == 0


def test_a_teacher_who_enrols_the_student_being_deleted_gets_the_unknown_answer(
    client: TestClient, scene: Scene, make_user: MakeUser, clean_db: str
) -> None:
    newcomer = make_user("newcomer@example.com")
    headers = signed_in(client, scene.teacher)

    response = with_a_deletion_in_flight(
        clean_db,
        newcomer.id,
        lambda: client.post(
            f"{SUBJECTS}/{scene.subject}/enrollments",
            json={"student_email": newcomer.email},
            headers=headers,
        ),
        "INSERT INTO enrollments",
    )

    assert response.status_code == 404, response.text
    assert count(clean_db, "enrollments", "student_id = :id", id=newcomer.id) == 0


# ---- chat ---------------------------------------------------------------------------------------


def test_an_account_deleted_while_the_answer_is_generated_is_401_and_stores_nothing(
    client: TestClient, world: World, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    statuses: list[int] = []
    probe = _probe(
        client,
        world,
        side_effect=lambda: statuses.append(
            delete_me(client, bearer(token), with_password(world.student.password)).status_code
        ),
    )
    _install(monkeypatch, probe)

    response = _ask(client, token, world)

    assert statuses == [204]
    assert response.status_code == 401, response.text
    assert world.stored() == (0, 0, 0)
    assert not exists(world.url, world.student.id)


def test_an_account_deleted_while_the_request_is_prepared_is_401_not_a_missing_enrolment(
    client: TestClient, world: World, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = RAGService._check_consent  # noqa: SLF001
    deleted: list[bool] = []

    def check_then_delete(self: RAGService, student_id: uuid.UUID, **kwargs: Any) -> None:
        original(self, student_id, **kwargs)
        if not deleted:
            deleted.append(True)
            run(world.url, "DELETE FROM users WHERE id = :id", id=world.student.id)

    monkeypatch.setattr(RAGService, "_check_consent", check_then_delete)

    response = _ask(client, token, world)

    assert response.status_code == 401, response.text
    assert world.stored() == (0, 0, 0)


def test_an_account_deleted_before_the_conversation_lookup_is_401_not_404(
    client: TestClient, world: World, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = _ask(client, token, world)
    assert first.status_code == 200, first.text
    conversation = first.json()["conversation_id"]
    original = RAGService._check_enrollment  # noqa: SLF001

    def enrolment_then_delete(self: RAGService, *args: Any, **kwargs: Any) -> None:
        original(self, *args, **kwargs)
        run(world.url, "DELETE FROM users WHERE id = :id", id=world.student.id)

    monkeypatch.setattr(RAGService, "_check_enrollment", enrolment_then_delete)

    response = _ask(client, token, world, conversation_id=conversation)

    assert response.status_code == 401, response.text


# ---- material deleted at the same time -----------------------------------------------------------


@pytest.mark.parametrize("target", ["document", "subject"])
def test_deleting_material_and_the_account_together_leaves_nothing_and_never_a_500(
    client: TestClient, make_user: MakeUser, clean_db: str, target: str
) -> None:
    rounds = 12
    for _ in range(rounds):
        run(clean_db, "TRUNCATE users, subjects CASCADE")
        scene = Scene(clean_db, make_user)
        document = str(scalar(clean_db, "SELECT id FROM documents LIMIT 1"))
        teacher_headers = signed_in(client, scene.teacher)
        ana_headers = signed_in(client, scene.ana)

        def delete_material(
            headers: dict[str, str] = teacher_headers,
            subject: str = scene.subject,
            doc: str = document,
        ) -> Any:
            if target == "document":
                return client.delete(f"{SUBJECTS}/{subject}/documents/{doc}", headers=headers)
            return client.delete(f"{SUBJECTS}/{subject}", headers=headers)

        with ThreadPoolExecutor(max_workers=2) as pool:
            material = pool.submit(delete_material)
            account = pool.submit(delete_me, client, ana_headers, with_password())
            statuses = (
                material.result(timeout=30).status_code,
                account.result(timeout=30).status_code,
            )

        assert statuses[1] in (204, 503), statuses  # a documented answer
        assert statuses[0] in (204, 404, 503), statuses
        if statuses[1] == 204:
            assert count(clean_db, "conversations", "student_id = :id", id=scene.ana.id) == 0
            assert not exists(clean_db, scene.ana.id)
        if statuses[1] == 503:  # nothing half done
            assert exists(clean_db, scene.ana.id)
        assert client.get(ME, headers=signed_in(client, scene.bea)).status_code == 200
