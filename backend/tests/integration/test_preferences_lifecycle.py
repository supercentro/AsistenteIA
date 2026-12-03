"""Retention, erasure and concurrency of the explanation preferences (`student-learning-profile`).

Real PostgreSQL, real rows and real locks. Every race ends in a documented answer, never an
unexpected failure, and leaves no row of a student who is no longer enrolled (design P7 and P13).
"""

import contextlib
import logging
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.repositories.enrollment_repository import ENROLLMENT_LOCK_SPACE, enrollment_lock_key
from tests.db_support import alembic_config, drop_everything
from tests.integration.helpers import MakeUser, bearer, build_app, login_token
from tests.integration.test_account_deletion_races import blocked_on
from tests.integration.test_preferences_api import ALL, CONSENT, Scene, one, rows, sign_in
from tests.sql_support import count, scalar

SUBJECTS = "/api/v1/subjects"


@pytest.fixture
def scene(clean_db: str, make_user: MakeUser) -> Scene:
    return Scene(clean_db, make_user)


@pytest.fixture
def client(clean_db: str) -> Iterator[TestClient]:
    app = build_app(clean_db, student_preferences_enabled=True)
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def unenrol(client: TestClient, scene: Scene, subject: str, student_id: str) -> Any:
    teacher = bearer(login_token(client, scene.teacher.email))
    return client.delete(f"{SUBJECTS}/{subject}/enrollments/{student_id}", headers=teacher)


def enrol(client: TestClient, scene: Scene, subject: str, email: str) -> Any:
    teacher = bearer(login_token(client, scene.teacher.email))
    return client.post(
        f"{SUBJECTS}/{subject}/enrollments", json={"student_email": email}, headers=teacher
    )


def store(client: TestClient, headers: dict[str, str], subject: str, **choices: str) -> None:
    assert client.put(one(subject), json=choices, headers=headers).status_code == 200


# ---- retention -----------------------------------------------------------------------------------


def test_unenrolment_removes_that_subjects_row_only_and_re_enrolment_starts_empty(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana, bea = sign_in(client, scene.ana), sign_in(client, scene.bea)
    store(client, ana, scene.algebra, answer_length="brief")
    store(client, ana, scene.physics, answer_length="detailed")
    store(client, bea, scene.algebra, answer_length="detailed")

    assert unenrol(client, scene, scene.algebra, scene.ana.id).status_code == 204

    assert (
        rows(clean_db, "student_id = :s AND subject_id = :sub", s=scene.ana.id, sub=scene.algebra)
        == 0
    )
    assert (
        rows(clean_db, "student_id = :s AND subject_id = :sub", s=scene.ana.id, sub=scene.physics)
        == 1
    )
    assert rows(clean_db, "student_id = :s", s=scene.bea.id) == 1
    assert enrol(client, scene, scene.algebra, scene.ana.email).status_code == 201
    assert client.get(one(scene.algebra), headers=ana).json()["answer_length"] is None


def test_unenrolling_a_student_without_a_row_works(client: TestClient, scene: Scene) -> None:
    assert unenrol(client, scene, scene.algebra, scene.ana.id).status_code == 204


def test_a_failed_unenrolment_keeps_the_row(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    store(client, ana, scene.algebra, answer_length="brief")
    stranger = "00000000-0000-0000-0000-000000000000"

    missing = unenrol(client, scene, scene.algebra, stranger)

    assert missing.status_code == 404
    assert rows(clean_db) == 1


def test_withdrawal_keeps_the_row(client: TestClient, scene: Scene, clean_db: str) -> None:
    ana = sign_in(client, scene.ana)
    store(client, ana, scene.algebra, answer_length="brief")

    assert client.delete(CONSENT, headers=ana).status_code == 200

    assert rows(clean_db) == 1


def test_deleting_the_account_removes_the_rows_and_nobody_elses(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana, bea = sign_in(client, scene.ana), sign_in(client, scene.bea)
    store(client, ana, scene.algebra, answer_length="brief")
    store(client, ana, scene.physics, answer_length="brief")
    store(client, bea, scene.algebra, answer_length="detailed")

    deleted = client.request(
        "DELETE", "/api/v1/users/me", json={"password": scene.ana.password}, headers=ana
    )

    assert deleted.status_code == 204
    assert rows(clean_db, "student_id = :s", s=scene.ana.id) == 0
    assert rows(clean_db, "student_id = :s", s=scene.bea.id) == 1


def test_deleting_a_subject_removes_its_rows(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    store(client, ana, scene.algebra, answer_length="brief")
    store(client, ana, scene.physics, answer_length="brief")
    teacher = bearer(login_token(client, scene.teacher.email))

    assert client.delete(f"{SUBJECTS}/{scene.algebra}", headers=teacher).status_code == 204

    assert rows(clean_db, "subject_id = :s", s=scene.algebra) == 0
    assert rows(clean_db, "subject_id = :s", s=scene.physics) == 1


# ---- a refused commit ---------------------------------------------------------------------------


@pytest.mark.parametrize("route", ["put", "delete_one", "delete_all"])
def test_a_refused_commit_is_an_error_and_the_row_is_as_before(
    client: TestClient,
    scene: Scene,
    clean_db: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    route: str,
) -> None:
    ana = sign_in(client, scene.ana)
    store(client, ana, scene.algebra, answer_length="brief")

    def refuse(session: Any) -> None:
        session.rollback()
        raise RuntimeError("the database refused the commit")

    monkeypatch.setattr("app.api.v1.endpoints.preferences.commit_or_rollback", refuse)
    monkeypatch.setattr("app.api.v1.endpoints.users.commit_or_rollback", refuse)
    with caplog.at_level(logging.INFO):
        if route == "put":
            response = client.put(
                one(scene.algebra), json={"answer_length": "detailed"}, headers=ana
            )
        elif route == "delete_one":
            response = client.delete(one(scene.algebra), headers=ana)
        else:
            response = client.delete(ALL, headers=ana)

    assert response.status_code == 500
    monkeypatch.undo()
    assert scalar(clean_db, "SELECT answer_length FROM student_subject_preferences") == "brief"
    assert "preferences replaced" not in caplog.text
    assert "preferences deleted" not in caplog.text


# ---- concurrency --------------------------------------------------------------------------------


OPEN: list["Held"] = []


@pytest.fixture(autouse=True)
def _release_held_connections() -> Iterator[None]:
    """A failing test must not leave a lock behind: the next test would wait for it forever."""
    yield
    while OPEN:
        held = OPEN.pop()
        with contextlib.suppress(Exception):
            held.connection.rollback()
        with contextlib.suppress(Exception):
            held.close()


class Held:
    """A connection that holds locks and uncommitted changes while a request waits for them."""

    def __init__(self, url: str) -> None:
        self.engine = create_engine(url)
        self.connection = self.engine.connect()
        OPEN.append(self)

    def lock_student_subject(self, student_id: str, subject_id: str) -> None:
        import uuid

        key = enrollment_lock_key(uuid.UUID(student_id), uuid.UUID(subject_id))
        self.execute(
            "SELECT pg_advisory_xact_lock(:space, :key)", space=ENROLLMENT_LOCK_SPACE, key=key
        )

    def execute(self, sql: str, **params: Any) -> None:
        self.connection.execute(text(sql), params)

    def release(self) -> None:
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()
        self.engine.dispose()


def while_held(
    url: str,
    held: Held,
    requests: list[Callable[[], Any]],
    waiting_in: str,
    *,
    at_least: int = 1,
) -> list[Any]:
    """Start the requests, wait until they block on `waiting_in`, commit `held`, return answers."""
    with ThreadPoolExecutor(max_workers=len(requests)) as pool:
        futures = [pool.submit(request) for request in requests]
        try:
            for _ in range(at_least):
                blocked_on(url, waiting_in)()
            assert not any(future.done() for future in futures)
        finally:
            held.release()
        answers = [future.result(timeout=30) for future in futures]
    held.close()
    return answers


def test_unenrolment_that_commits_first_makes_the_put_a_404_and_leaves_no_row(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    held = Held(clean_db)
    held.lock_student_subject(scene.ana.id, scene.algebra)
    held.execute(
        "DELETE FROM enrollments WHERE student_id = :s AND subject_id = :sub",
        s=scene.ana.id,
        sub=scene.algebra,
    )

    (answer,) = while_held(
        clean_db,
        held,
        [lambda: client.put(one(scene.algebra), json={"answer_length": "brief"}, headers=ana)],
        "pg_advisory_xact_lock",
    )

    assert answer.status_code == 404, answer.text
    assert rows(clean_db) == 0


def test_a_put_that_commits_first_is_removed_by_the_unenrolment(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    # A consent write in flight keeps the put waiting for the shared lock of the user row, after it
    # holds the advisory lock; the unenrolment then queues behind the put on that advisory lock.
    held = Held(clean_db)
    held.execute("SELECT id FROM users WHERE id = :s FOR NO KEY UPDATE", s=scene.ana.id)

    answers = None
    with ThreadPoolExecutor(max_workers=2) as pool:
        put = pool.submit(
            lambda: client.put(one(scene.algebra), json={"answer_length": "brief"}, headers=ana)
        )
        blocked_on(clean_db, "FROM users")()
        gone = pool.submit(lambda: unenrol(client, scene, scene.algebra, scene.ana.id))
        blocked_on(clean_db, "pg_advisory_xact_lock")()
        held.release()
        answers = (put.result(timeout=30), gone.result(timeout=30))
    held.close()

    assert answers[0].status_code == 200
    assert answers[1].status_code == 204
    assert rows(clean_db) == 0
    assert (
        count(
            clean_db,
            "enrollments",
            "student_id = :s AND subject_id = :sub",
            s=scene.ana.id,
            sub=scene.algebra,
        )
        == 0
    )


def test_a_withdrawal_in_flight_gives_the_put_a_403_not_an_error(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    held = Held(clean_db)
    held.execute(
        "UPDATE users SET consent_withdrawn_version = consent_version, consent_version = NULL "
        "WHERE id = :s",
        s=scene.ana.id,
    )

    (answer,) = while_held(
        clean_db,
        held,
        [lambda: client.put(one(scene.algebra), json={"answer_length": "brief"}, headers=ana)],
        "FROM users",
    )

    assert answer.status_code == 403, answer.text
    assert answer.json()["code"] == "CONSENT_REQUIRED"
    assert rows(clean_db) == 0


def test_an_account_deleted_while_the_put_waits_is_401_and_leaves_no_row(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    held = Held(clean_db)
    held.execute("DELETE FROM users WHERE id = :s", s=scene.ana.id)

    (answer,) = while_held(
        clean_db,
        held,
        [lambda: client.put(one(scene.algebra), json={"answer_length": "brief"}, headers=ana)],
        "FROM users",
    )

    assert answer.status_code == 401, answer.text
    assert rows(clean_db) == 0


def test_a_subject_deleted_while_the_put_writes_is_404_and_leaves_no_row(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    held = Held(clean_db)
    held.execute("DELETE FROM subjects WHERE id = :s", s=scene.algebra)

    (answer,) = while_held(
        clean_db,
        held,
        [lambda: client.put(one(scene.algebra), json={"answer_length": "brief"}, headers=ana)],
        "student_subject_preferences",
    )

    assert answer.status_code == 404, answer.text
    assert rows(clean_db) == 0


def test_two_puts_of_one_student_and_subject_leave_one_row_and_no_failure(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    held = Held(clean_db)
    held.lock_student_subject(scene.ana.id, scene.algebra)

    answers = while_held(
        clean_db,
        held,
        [
            lambda: client.put(one(scene.algebra), json={"answer_length": "brief"}, headers=ana),
            lambda: client.put(one(scene.algebra), json={"answer_length": "detailed"}, headers=ana),
        ],
        "pg_advisory_xact_lock",
        at_least=2,
    )

    assert [answer.status_code for answer in answers] == [200, 200]
    assert rows(clean_db) == 1
    final = scalar(clean_db, "SELECT answer_length FROM student_subject_preferences")
    assert final in {"brief", "detailed"}


def test_a_put_committed_after_a_delete_all_survives(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    store(client, ana, scene.physics, answer_length="detailed")
    held = Held(clean_db)
    held.lock_student_subject(scene.ana.id, scene.algebra)

    with ThreadPoolExecutor(max_workers=1) as pool:
        put = pool.submit(
            lambda: client.put(one(scene.algebra), json={"answer_length": "brief"}, headers=ana)
        )
        blocked_on(clean_db, "pg_advisory_xact_lock")()
        deleted = client.delete(ALL, headers=ana)  # does not wait for the put
        held.release()
        answer = put.result(timeout=30)
    held.close()

    assert deleted.status_code == 204
    assert answer.status_code == 200
    assert rows(clean_db, "subject_id = :s", s=scene.physics) == 0
    assert rows(clean_db, "subject_id = :s", s=scene.algebra) == 1


def test_an_unenrolment_that_meets_an_account_deletion_in_flight_is_answered_and_removes_everything(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    store(client, ana, scene.algebra, answer_length="brief")
    held = Held(clean_db)
    held.execute("DELETE FROM users WHERE id = :s", s=scene.ana.id)

    (answer,) = while_held(
        clean_db,
        held,
        [lambda: unenrol(client, scene, scene.algebra, scene.ana.id)],
        "DELETE FROM enrollments",
    )

    assert answer.status_code in {204, 404}, answer.text
    assert rows(clean_db, "student_id = :s", s=scene.ana.id) == 0
    assert count(clean_db, "users", "id = :s", s=scene.ana.id) == 0


def test_an_account_deletion_that_meets_an_unenrolment_in_flight_does_not_deadlock(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    ana = sign_in(client, scene.ana)
    store(client, ana, scene.algebra, answer_length="brief")
    held = Held(clean_db)
    held.lock_student_subject(scene.ana.id, scene.algebra)
    held.execute(
        "DELETE FROM enrollments WHERE student_id = :s AND subject_id = :sub",
        s=scene.ana.id,
        sub=scene.algebra,
    )

    with ThreadPoolExecutor(max_workers=1) as pool:
        deletion = pool.submit(
            lambda: client.request(
                "DELETE", "/api/v1/users/me", json={"password": scene.ana.password}, headers=ana
            )
        )
        blocked_on(clean_db, "DELETE FROM users")()
        # The unenrolment goes on with the rows the deletion may be waiting for.
        held.execute(
            "DELETE FROM student_subject_preferences WHERE student_id = :s AND subject_id = :sub",
            s=scene.ana.id,
            sub=scene.algebra,
        )
        held.release()
        answer = deletion.result(timeout=30)
    held.close()

    assert answer.status_code == 204, answer.text
    assert rows(clean_db) == 0


def test_the_lock_order_of_put_and_unenrolment_is_the_one_of_the_chat_store_step(
    clean_db: str,
) -> None:
    from app.services.preference_service import PreferenceService

    source = PreferenceService.save.__code__.co_names
    assert source.index("lock_student_subject") < source.index("lock_for_consent_read")
    del clean_db


# ---- the deployment order (decision Q12) ---------------------------------------------------------


def test_a_code_without_the_table_answers_500_on_unenrolment_and_keeps_the_enrolment(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    """Without migration 0011 the removal of an enrolment fails whole: a deploy-order rule."""
    run_sql = create_engine(clean_db)
    try:
        with run_sql.begin() as connection:
            connection.execute(text("DROP TABLE student_subject_preferences"))
        failed = unenrol(client, scene, scene.algebra, scene.ana.id)
        assert failed.status_code == 500, failed.text
        assert (
            count(
                clean_db,
                "enrollments",
                "student_id = :s AND subject_id = :sub",
                s=scene.ana.id,
                sub=scene.algebra,
            )
            == 1
        )
        assert (
            scalar(
                clean_db, "SELECT last_unenrolment_at FROM subjects WHERE id = :s", s=scene.algebra
            )
            is None
        )
    finally:
        run_sql.dispose()
        drop_everything(clean_db)
        command.upgrade(alembic_config(clean_db), "head")  # the next tests need the table back


def test_after_the_migration_the_unenrolment_works(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    assert unenrol(client, scene, scene.algebra, scene.ana.id).status_code == 204
    assert count(clean_db, "enrollments", "student_id = :s", s=scene.ana.id) == 1
