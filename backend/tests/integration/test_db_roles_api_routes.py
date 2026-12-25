"""Every API route runs under the application role and its persisted state is asserted
(change `database-least-privilege`, task 9.2).

The API is the real application (`create_app`) connected as the application role of a database
prepared like production (bootstrap, migrations to head, grants). Every write is read back with the
administrator in a separate session, because a write that fails at commit after the answer was
sent would otherwise look successful. Documents are processed by the real ingestion service under
the worker role, and retrieved with `find_similar` under the application role.
`tests/integration/test_least_privilege_coverage.py` fails when a route has no scenario here.
"""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient

from app.core.database import create_db_engine, create_session_factory
from app.models.user import UserRole
from app.rag.embedder import FakeEmbedder
from app.repositories.chunk_repository import ChunkRepository, SearchActor
from app.services.ingestion_service import Outcome
from tests.activity_support import Classroom, at
from tests.db_admin_support import Cluster
from tests.db_admin_support import cluster as cluster  # noqa: F401  (fixture)
from tests.db_admin_support import scratch_database as scratch_database  # noqa: F401  (fixture)
from tests.db_roles_support import own_database as own_database
from tests.integration.helpers import (
    DEFAULT_PASSWORD,
    bearer,
    build_app,
    insert_enrollment,
    insert_subject,
    insert_user,
    login_token,
)
from tests.integration.test_ingestion_end_to_end import PDF_LIMITS, linux_only
from tests.pdf_support import pdf_with_pages
from tests.service_support import built_service
from tests.sql_support import insert_chunk as insert_chunk_row
from tests.sql_support import insert_document as insert_document_row
from tests.sql_support import run

API = "/api/v1"
CURRENT = "2026-12-v3"
MARKDOWN = b"# Limits\n\nA limit describes the value a function approaches near a point."
TEXT = b"Derivatives measure the rate of change of a function over time."

# Change `admin-security`: the sign-out and second-factor scenarios live with the other
# account-security ones; `SCENARIOS` looks them up here by name.
from tests.integration import test_db_roles_account_security as account_security  # noqa: E402

logout_revokes_under_the_app_role = (
    account_security.test_the_application_role_signs_out_with_its_one_column
)
verify_runs_under_the_app_role = (
    account_security.test_an_administrator_signs_in_in_two_steps_under_the_restricted_roles
)

SCENARIOS = {
    (
        "POST",
        f"{API}/subjects/{{subject_id}}/practice/{{document_id}}/attempts",
    ): "test_saved_practice_is_written_and_deleted_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/practice-history",
    ): "test_saved_practice_is_written_and_deleted_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/practice-history/{{attempt_id}}",
    ): "test_saved_practice_is_written_and_deleted_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/practice-progress",
    ): "test_saved_practice_is_written_and_deleted_under_the_app_role",
    (
        "DELETE",
        f"{API}/subjects/{{subject_id}}/practice-history/{{attempt_id}}",
    ): "test_saved_practice_is_written_and_deleted_under_the_app_role",
    (
        "DELETE",
        f"{API}/subjects/{{subject_id}}/practice-history",
    ): "test_saved_practice_is_written_and_deleted_under_the_app_role",
    (
        "DELETE",
        f"{API}/users/me/practice-history",
    ): "test_saved_practice_is_written_and_deleted_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/practice-evolution/{{document_id}}",
    ): "test_learning_progress_is_read_under_the_app_role",
    (
        "GET",
        f"{API}/users/me/practice-overview",
    ): "test_learning_progress_is_read_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/practice-recommendations",
    ): "test_practice_recommendations_are_read_under_the_app_role",
    ("GET", f"{API}/health"): "test_registration_login_profile_and_consent_are_persisted",
    ("POST", f"{API}/auth/register"): "test_registration_login_profile_and_consent_are_persisted",
    ("POST", f"{API}/auth/login"): "test_registration_login_profile_and_consent_are_persisted",
    ("POST", f"{API}/auth/logout"): "logout_revokes_under_the_app_role",
    ("POST", f"{API}/auth/mfa/verify"): "verify_runs_under_the_app_role",
    ("GET", f"{API}/users/me"): "test_registration_login_profile_and_consent_are_persisted",
    (
        "POST",
        f"{API}/users/me/consent",
    ): "test_registration_login_profile_and_consent_are_persisted",
    (
        "DELETE",
        f"{API}/users/me/consent",
    ): "test_registration_login_profile_and_consent_are_persisted",
    (
        "DELETE",
        f"{API}/users/me",
    ): "test_an_account_is_deleted_under_the_app_role_with_its_dependants",
    ("GET", f"{API}/subjects"): "test_subjects_and_enrollments_are_persisted_and_cascade",
    ("POST", f"{API}/subjects"): "test_subjects_and_enrollments_are_persisted_and_cascade",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}",
    ): "test_subjects_and_enrollments_are_persisted_and_cascade",
    (
        "DELETE",
        f"{API}/subjects/{{subject_id}}",
    ): "test_subjects_and_enrollments_are_persisted_and_cascade",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/enrollments",
    ): "test_subjects_and_enrollments_are_persisted_and_cascade",
    (
        "POST",
        f"{API}/subjects/{{subject_id}}/enrollments",
    ): "test_subjects_and_enrollments_are_persisted_and_cascade",
    (
        "DELETE",
        f"{API}/subjects/{{subject_id}}/enrollments/{{student_id}}",
    ): "test_subjects_and_enrollments_are_persisted_and_cascade",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/activity",
    ): "test_the_teacher_activity_route_reads_under_the_app_role_and_writes_nothing",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/activity/topics",
    ): "test_topics_are_written_read_and_ranked_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/activity/signals",
    ): "test_the_learning_signals_are_read_under_the_app_role_and_write_nothing",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/documents/{{document_id}}/topics",
    ): "test_topics_are_written_read_and_ranked_under_the_app_role",
    (
        "PUT",
        f"{API}/subjects/{{subject_id}}/documents/{{document_id}}/topics",
    ): "test_topics_are_written_read_and_ranked_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/documents",
    ): "test_text_and_markdown_are_uploaded_processed_retrieved_and_deleted",
    (
        "POST",
        f"{API}/subjects/{{subject_id}}/documents",
    ): "test_text_and_markdown_are_uploaded_processed_retrieved_and_deleted",
    (
        "DELETE",
        f"{API}/subjects/{{subject_id}}/documents/{{document_id}}",
    ): "test_text_and_markdown_are_uploaded_processed_retrieved_and_deleted",
    ("POST", f"{API}/chat"): "test_chat_and_conversations_are_persisted_and_cascade",
    ("GET", f"{API}/conversations"): "test_chat_and_conversations_are_persisted_and_cascade",
    (
        "GET",
        f"{API}/conversations/{{conversation_id}}/messages",
    ): "test_chat_and_conversations_are_persisted_and_cascade",
    (
        "DELETE",
        f"{API}/conversations/{{conversation_id}}",
    ): "test_chat_and_conversations_are_persisted_and_cascade",
    (
        "DELETE",
        f"{API}/users/me/conversations",
    ): "test_chat_and_conversations_are_persisted_and_cascade",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/preferences",
    ): "test_explanation_preferences_are_written_read_and_deleted_under_the_app_role",
    (
        "PUT",
        f"{API}/subjects/{{subject_id}}/preferences",
    ): "test_explanation_preferences_are_written_read_and_deleted_under_the_app_role",
    (
        "DELETE",
        f"{API}/subjects/{{subject_id}}/preferences",
    ): "test_explanation_preferences_are_written_read_and_deleted_under_the_app_role",
    (
        "DELETE",
        f"{API}/users/me/preferences",
    ): "test_explanation_preferences_are_written_read_and_deleted_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/documents/{{document_id}}/practice-questions",
    ): "test_practice_questions_are_written_and_deleted_under_the_app_role",
    (
        "POST",
        f"{API}/subjects/{{subject_id}}/documents/{{document_id}}/practice-questions",
    ): "test_practice_questions_are_written_and_deleted_under_the_app_role",
    (
        "PUT",
        f"{API}/subjects/{{subject_id}}/practice-questions/{{question_id}}",
    ): "test_practice_questions_are_written_and_deleted_under_the_app_role",
    (
        "DELETE",
        f"{API}/subjects/{{subject_id}}/practice-questions/{{question_id}}",
    ): "test_practice_questions_are_written_and_deleted_under_the_app_role",
    (
        "POST",
        f"{API}/subjects/{{subject_id}}/practice-questions/{{question_id}}/publish",
    ): "test_practice_questions_are_written_and_deleted_under_the_app_role",
    (
        "POST",
        f"{API}/subjects/{{subject_id}}/practice-questions/{{question_id}}/unpublish",
    ): "test_practice_questions_are_written_and_deleted_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/practice",
    ): "test_published_practice_is_read_under_the_app_role",
    (
        "GET",
        f"{API}/subjects/{{subject_id}}/practice/{{document_id}}",
    ): "test_published_practice_is_read_under_the_app_role",
    ("GET", f"{API}/admin/llm-usage"): "test_the_usage_figures_are_read_under_the_app_role",
    ("GET", f"{API}/admin/rag-quality/runs"): "test_quality_results_need_only_the_account_read",
    (
        "GET",
        f"{API}/admin/rag-quality/runs/{{run_id}}",
    ): "test_quality_results_need_only_the_account_read",
    (
        "GET",
        f"{API}/admin/rag-quality/comparison",
    ): "test_quality_results_need_only_the_account_read",
}


@contextmanager
def api(cluster: Cluster, database: str, **overrides: object) -> Iterator[TestClient]:
    app = build_app(cluster.role_url("app", database), **overrides)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def rows(cluster: Cluster, database: str, sql: str) -> list[tuple[Any, ...]]:
    with cluster.admin_connection(database) as conn:
        return [tuple(r) for r in conn.execute(sql).fetchall()]


def one(cluster: Cluster, database: str, sql: str) -> Any:
    found = rows(cluster, database, sql)
    assert len(found) == 1, (sql, found)
    return found[0][0]


def teacher_and_subject(cluster: Cluster, database: str, client: TestClient) -> tuple[Any, ...]:
    """A teacher (inserted by the administrator), their token and a subject created by the API."""
    teacher = insert_user(cluster.admin(database), "route.teacher@example.com", UserRole.TEACHER)
    headers = bearer(login_token(client, teacher.email, DEFAULT_PASSWORD))
    created = client.post(f"{API}/subjects", json={"name": "Calculus"}, headers=headers)
    assert created.status_code == 201, created.text
    return teacher, headers, created.json()["id"]


def test_registration_login_profile_and_consent_are_persisted(
    cluster: Cluster, own_database: str
) -> None:
    with api(cluster, own_database) as client:
        assert client.get(f"{API}/health").status_code == 200

        registered = client.post(
            f"{API}/auth/register",
            json={"name": "Ana", "email": "ana.route@example.com", "password": DEFAULT_PASSWORD},
        )
        assert registered.status_code == 201
        assert registered.json()["role"] == "student"
        user_id = registered.json()["id"]
        assert (
            one(cluster, own_database, f"SELECT role::text FROM users WHERE id = '{user_id}'")
            == "student"
        )

        headers = bearer(login_token(client, "ana.route@example.com", DEFAULT_PASSWORD))
        me = client.get(f"{API}/users/me", headers=headers)
        assert me.status_code == 200 and me.json()["id"] == user_id
        assert me.json()["consent_version"] is None

        consent = client.post(
            f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers
        )
        assert consent.status_code == 200
        assert rows(
            cluster,
            own_database,
            "SELECT consent_version, consent_accepted_at IS NOT NULL FROM users "
            f"WHERE id = '{user_id}'",
        ) == [(CURRENT, True)]

        withdrawn = client.delete(f"{API}/users/me/consent", headers=headers)
        assert withdrawn.status_code == 200, withdrawn.text
        assert rows(
            cluster,
            own_database,
            "SELECT consent_version, consent_withdrawn_version, consent_withdrawn_at IS NOT NULL "
            f"FROM users WHERE id = '{user_id}'",
        ) == [(None, CURRENT, True)]


def test_subjects_and_enrollments_are_persisted_and_cascade(
    cluster: Cluster, own_database: str
) -> None:
    student = insert_user(
        cluster.admin(own_database), "route.student@example.com", UserRole.STUDENT
    )
    with api(cluster, own_database) as client:
        teacher, headers, subject = teacher_and_subject(cluster, own_database, client)
        student_headers = bearer(login_token(client, student.email, DEFAULT_PASSWORD))
        assert (
            one(cluster, own_database, f"SELECT name FROM subjects WHERE id = '{subject}'")
            == "Calculus"
        )
        assert [s["id"] for s in client.get(f"{API}/subjects", headers=headers).json()] == [subject]
        assert client.get(f"{API}/subjects/{subject}", headers=headers).status_code == 200

        enrolled = client.post(
            f"{API}/subjects/{subject}/enrollments",
            json={"student_email": student.email},
            headers=headers,
        )
        assert enrolled.status_code == 201
        assert (
            one(
                cluster,
                own_database,
                f"SELECT count(*) FROM enrollments WHERE subject_id = '{subject}'",
            )
            == 1
        )
        listed = client.get(f"{API}/subjects/{subject}/enrollments", headers=headers).json()
        assert [e["student_email"] for e in listed] == [student.email]
        assert client.get(f"{API}/subjects/{subject}", headers=student_headers).status_code == 200

        removed = client.delete(
            f"{API}/subjects/{subject}/enrollments/{student.id}", headers=headers
        )
        assert removed.status_code == 204
        assert (
            one(
                cluster,
                own_database,
                f"SELECT count(*) FROM enrollments WHERE subject_id = '{subject}'",
            )
            == 0
        )

        client.post(
            f"{API}/subjects/{subject}/enrollments",
            json={"student_email": student.email},
            headers=headers,
        )
        deleted = client.delete(f"{API}/subjects/{subject}", headers=headers)
        assert deleted.status_code == 204
        for table in ("subjects", "enrollments"):  # the cascade removed the children as well
            column = "id" if table == "subjects" else "subject_id"
            assert (
                one(
                    cluster,
                    own_database,
                    f"SELECT count(*) FROM {table} WHERE {column} = '{subject}'",
                )
                == 0
            )
        assert teacher is not None


def upload(
    client: TestClient, headers: dict[str, str], subject: str, name: str, body: bytes, kind: str
) -> Any:
    return client.post(
        f"{API}/subjects/{subject}/documents", files={"file": (name, body, kind)}, headers=headers
    )


def retrieve(url: str, actor: SearchActor, subject: uuid.UUID, question: str) -> list[Any]:
    engine = create_db_engine(url)
    try:
        with create_session_factory(engine)() as session:
            vector = FakeEmbedder().embed([question])[0]
            return ChunkRepository(session).find_similar(actor, subject, vector, top_k=5)
    finally:
        engine.dispose()


def test_text_and_markdown_are_uploaded_processed_retrieved_and_deleted(
    cluster: Cluster, own_database: str
) -> None:
    with api(cluster, own_database) as client:
        teacher, headers, subject = teacher_and_subject(cluster, own_database, client)
        accepted = [
            upload(client, headers, subject, "calculus.txt", TEXT, "text/plain"),
            upload(client, headers, subject, "limits.md", MARKDOWN, "text/markdown"),
        ]
        assert [r.status_code for r in accepted] == [202, 202]
        ids = [r.json()["id"] for r in accepted]
        # persisted by the commit that preceded the 202: pending documents with their bytes
        assert rows(
            cluster,
            own_database,
            "SELECT d.status::text, j.payload IS NOT NULL, j.locked_by FROM documents d "
            "JOIN ingestion_jobs j ON j.document_id = d.id "
            f"WHERE d.subject_id = '{subject}' ORDER BY d.filename",
        ) == [("pending", True, None), ("pending", True, None)]

        worker_url = cluster.role_url("worker", own_database)
        with built_service(worker_url) as built:  # the real service under the worker role
            assert [built.service.run_once(), built.service.run_once()] == [Outcome.READY] * 2
        assert rows(
            cluster,
            own_database,
            "SELECT status::text, chunks_count > 0 FROM documents "
            f"WHERE subject_id = '{subject}' ORDER BY filename",
        ) == [("ready", True), ("ready", True)]
        assert (
            one(
                cluster,
                own_database,
                "SELECT count(*) FROM ingestion_jobs WHERE payload IS NOT NULL",
            )
            == 0
        )

        listed = client.get(f"{API}/subjects/{subject}/documents", headers=headers).json()
        assert {d["status"] for d in listed} == {"ready"}

        app_url = cluster.role_url("app", own_database)  # find_similar under the application role
        hits = retrieve(
            app_url,
            SearchActor(uuid.UUID(str(teacher.id)), UserRole.TEACHER),
            uuid.UUID(subject),
            "rate of change of a function",
        )
        assert hits and hits[0].document_filename == "calculus.txt"

        first = ids[0]
        assert (
            client.delete(
                f"{API}/subjects/{subject}/documents/{first}", headers=headers
            ).status_code
            == 204
        )
        assert (
            one(cluster, own_database, f"SELECT count(*) FROM documents WHERE id = '{first}'") == 0
        )
        assert (
            one(
                cluster,
                own_database,
                f"SELECT count(*) FROM document_chunks WHERE document_id = '{first}'",
            )
            == 0
        )
        assert (
            one(
                cluster,
                own_database,
                f"SELECT count(*) FROM ingestion_jobs WHERE document_id = '{first}'",
            )
            == 0
        )


@linux_only
def test_a_pdf_is_uploaded_processed_with_its_pages_and_retrieved(
    cluster: Cluster, own_database: str
) -> None:
    pdf = pdf_with_pages(
        ["Limits and continuity of functions", "Series converge when their terms shrink"]
    )
    with api(cluster, own_database) as client:
        teacher, headers, subject = teacher_and_subject(cluster, own_database, client)
        response = upload(client, headers, subject, "analysis.pdf", pdf, "application/pdf")
        assert response.status_code == 202
        with built_service(cluster.role_url("worker", own_database), pdf=PDF_LIMITS) as built:
            assert built.service.run_once() is Outcome.READY
        hits = retrieve(
            cluster.role_url("app", own_database),
            SearchActor(uuid.UUID(str(teacher.id)), UserRole.TEACHER),
            uuid.UUID(subject),
            "series converge when their terms shrink",
        )
        assert {hit.page_number for hit in hits} == {1, 2}
        assert (
            one(
                cluster,
                own_database,
                f"SELECT status::text FROM documents WHERE id = '{response.json()['id']}'",
            )
            == "ready"
        )


def test_chat_and_conversations_are_persisted_and_cascade(
    cluster: Cluster, own_database: str
) -> None:
    admin = cluster.admin(own_database)
    teacher = insert_user(admin, "chat.teacher@example.com", UserRole.TEACHER)
    student = insert_user(admin, "chat.student@example.com", UserRole.STUDENT)
    subject = insert_subject(admin, teacher.id)
    insert_enrollment(admin, subject, student.id)
    content = "limits describe the value a function approaches"
    vector = "[" + ",".join(repr(v) for v in FakeEmbedder().embed([content])[0]) + "]"
    document = insert_document_row(admin, uuid.UUID(subject), "limits.pdf", "ready")
    insert_chunk_row(
        admin, document, uuid.UUID(subject), embedding=vector, content=content, page_number=4
    )

    def count(table: str) -> int:
        return int(one(cluster, own_database, f"SELECT count(*) FROM {table}"))

    with api(cluster, own_database) as client:
        headers = bearer(login_token(client, student.email, DEFAULT_PASSWORD))
        consent = client.post(
            f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers
        )
        assert consent.status_code == 200

        first = client.post(
            f"{API}/chat", json={"subject_id": subject, "message": content}, headers=headers
        )
        assert first.status_code == 200, first.text
        conversation = first.json()["conversation_id"]
        assert (count("conversations"), count("messages"), count("message_sources")) == (1, 2, 1)
        assert rows(
            cluster,
            own_database,
            "SELECT document_filename, page_number, rank FROM message_sources",
        ) == [("limits.pdf", 4, 1)]

        again = client.post(
            f"{API}/chat",
            json={"subject_id": subject, "conversation_id": conversation, "message": content},
            headers=headers,
        )
        assert again.status_code == 200, again.text
        assert (count("conversations"), count("messages"), count("message_sources")) == (1, 4, 2)

        listed = client.get(f"{API}/conversations", headers=headers)
        assert [c["id"] for c in listed.json()] == [conversation]
        history = client.get(f"{API}/conversations/{conversation}/messages", headers=headers)
        assert history.status_code == 200 and len(history.json()) == 4
        cited = next(m for m in history.json() if m["sources"])["sources"][0]
        assert cited["document_id"] == str(document) and cited["snippet"] == content

        # DELETE of the conversation alone: the children go through ON DELETE CASCADE, because the
        # application role has no DELETE privilege on messages or message_sources.
        assert (
            client.delete(f"{API}/conversations/{conversation}", headers=headers).status_code == 204
        )
        assert (count("conversations"), count("messages"), count("message_sources")) == (0, 0, 0)

        assert (
            client.post(
                f"{API}/chat", json={"subject_id": subject, "message": content}, headers=headers
            ).status_code
            == 200
        )
        assert count("conversations") == 1

        outsider = insert_user(admin, "chat.outsider@example.com", UserRole.STUDENT)
        outsider_headers = bearer(login_token(client, outsider.email, DEFAULT_PASSWORD))
        client.post(
            f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=outsider_headers
        )
        not_enrolled = client.post(
            f"{API}/chat",
            json={"subject_id": subject, "message": content},
            headers=outsider_headers,
        )
        unknown = client.post(
            f"{API}/chat",
            json={"subject_id": str(uuid.uuid4()), "message": content},
            headers=outsider_headers,
        )
        assert (not_enrolled.status_code, unknown.status_code) == (403, 404)
        assert count("conversations") == 1

        assert client.delete(f"{API}/users/me/conversations", headers=headers).status_code == 204
        assert (count("conversations"), count("messages"), count("message_sources")) == (0, 0, 0)


def test_an_account_is_deleted_under_the_app_role_with_its_dependants(
    cluster: Cluster, own_database: str
) -> None:
    """E3: the app role holds `DELETE` on `users` only; the foreign keys remove the rest."""
    admin = cluster.admin(own_database)
    teacher = insert_user(admin, "erase.teacher@example.com", UserRole.TEACHER)
    student = insert_user(admin, "erase.student@example.com", UserRole.STUDENT)
    other = insert_user(admin, "erase.other@example.com", UserRole.STUDENT)
    subject = insert_subject(admin, teacher.id)
    insert_enrollment(admin, subject, student.id)
    insert_enrollment(admin, subject, other.id)
    content = "limits describe the value a function approaches"
    vector = "[" + ",".join(repr(v) for v in FakeEmbedder().embed([content])[0]) + "]"
    document = insert_document_row(admin, uuid.UUID(subject), "limits.pdf", "ready")
    insert_chunk_row(
        admin, document, uuid.UUID(subject), embedding=vector, content=content, page_number=4
    )

    def count(table: str, where: str = "true") -> int:
        return int(one(cluster, own_database, f"SELECT count(*) FROM {table} WHERE {where}"))

    with api(cluster, own_database) as client:
        for person in (student, other):
            headers = bearer(login_token(client, person.email, DEFAULT_PASSWORD))
            client.post(
                f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers
            )
            asked = client.post(
                f"{API}/chat", json={"subject_id": subject, "message": content}, headers=headers
            )
            assert asked.status_code == 200, asked.text
        headers = bearer(login_token(client, student.email, DEFAULT_PASSWORD))
        scoped = f"subject_id = '{subject}'"
        assert count("conversations", scoped) == 2

        wrong = client.request(
            "DELETE", f"{API}/users/me", json={"password": "not-the-password-1"}, headers=headers
        )
        deleted = client.request(
            "DELETE", f"{API}/users/me", json={"password": DEFAULT_PASSWORD}, headers=headers
        )
        again = client.request(
            "DELETE", f"{API}/users/me", json={"password": DEFAULT_PASSWORD}, headers=headers
        )
        owner = bearer(login_token(client, teacher.email, DEFAULT_PASSWORD))
        refused = client.request(
            "DELETE", f"{API}/users/me", json={"password": DEFAULT_PASSWORD}, headers=owner
        )

    assert (wrong.status_code, deleted.status_code, again.status_code) == (403, 204, 401)
    assert refused.status_code == 409
    assert count("users", f"id = '{student.id}'") == 0
    assert count("enrollments", f"student_id = '{student.id}'") == 0
    assert count("conversations", f"student_id = '{student.id}'") == 0
    # the other student, the teacher, the subject and the material are untouched
    # the database is shared with other scenarios of the module: count only this scenario's rows
    ours = f"'{teacher.id}', '{student.id}', '{other.id}'"
    after = (
        count("users", f"id IN ({ours})"),
        count("enrollments", f"subject_id = '{subject}'"),
        count("subjects", f"id = '{subject}'"),
    )
    assert after == (2, 1, 1), after
    mine = f"conversation_id IN (SELECT id FROM conversations WHERE subject_id = '{subject}')"
    kept = (
        count("conversations", f"subject_id = '{subject}'"),
        count("messages", mine),
        count("message_sources", f"message_id IN (SELECT id FROM messages WHERE {mine})"),
    )
    assert kept == (1, 2, 1), kept
    assert (
        count("documents", f"subject_id = '{subject}'"),
        count("document_chunks", f"subject_id = '{subject}'"),
    ) == (1, 1)


ACTIVITY_TABLES = (
    "users",
    "subjects",
    "enrollments",
    "documents",
    "document_chunks",
    "conversations",
    "messages",
    "message_sources",
)


def test_topics_are_written_read_and_ranked_under_the_app_role(
    cluster: Cluster, own_database: str
) -> None:
    switches = {"teacher_activity_enabled": True, "teacher_topics_enabled": True}
    with api(cluster, own_database, **switches) as client:
        teacher, headers, _ = teacher_and_subject(cluster, own_database, client)
        room = Classroom(cluster.admin(own_database), students=5, teacher=uuid.UUID(teacher.id))
        for student in room.students:
            room.turn(student, at("2026-03-03"), "cited")
        subject, document = room.subject, room.document_a
        body = {"revision": 0, "topics": [{"title": "Unit", "start_page": 1, "end_page": 1}]}

        empty = client.get(f"{API}/subjects/{subject}/documents/{document}/topics", headers=headers)
        assert empty.status_code == 200 and empty.json()["revision"] == 0
        created = client.put(
            f"{API}/subjects/{subject}/documents/{document}/topics", json=body, headers=headers
        )
        assert created.status_code == 200, created.text
        # every kind of write the role needs: lock, update of the set, delete and insert of topics
        cleared = client.put(
            f"{API}/subjects/{subject}/documents/{document}/topics",
            json={"revision": 1, "topics": []},
            headers=headers,
        )
        assert cleared.status_code == 200, cleared.text
        assert one(cluster, own_database, "SELECT count(*) FROM document_topics") == 0
        assert (
            one(
                cluster,
                own_database,
                "SELECT revision = 2 AND ranges_changed_at IS NOT NULL FROM document_topic_sets",
            )
            is True
        )
        ranking = client.get(f"{API}/subjects/{subject}/activity/topics", headers=headers)
        assert ranking.status_code == 200, ranking.text

        deleted = client.delete(f"{API}/subjects/{subject}/documents/{document}", headers=headers)
        assert deleted.status_code == 204, deleted.text
        assert one(cluster, own_database, "SELECT count(*) FROM document_topic_sets") == 0


def test_the_learning_signals_are_read_under_the_app_role_and_write_nothing(
    cluster: Cluster, own_database: str
) -> None:
    switches = {
        "teacher_activity_enabled": True,
        "teacher_topics_enabled": True,
        "teacher_signals_enabled": True,
    }
    with api(cluster, own_database, **switches) as client:
        teacher, headers, _ = teacher_and_subject(cluster, own_database, client)
        room = Classroom(cluster.admin(own_database), students=10, teacher=uuid.UUID(teacher.id))
        subject, document = room.subject, room.document_a
        created = client.put(
            f"{API}/subjects/{subject}/documents/{document}/topics",
            json={"revision": 0, "topics": [{"title": "Unit", "start_page": 1, "end_page": 1}]},
            headers=headers,
        )
        assert created.status_code == 200, created.text
        ended = datetime.now(UTC) - timedelta(days=14)  # inside an ended week
        for index, student in enumerate(room.students):
            room.turn(student, ended, "cited")
            if index < 5:  # the helper writes a fixed question: five students declare instead
                run(
                    cluster.admin(own_database),
                    "UPDATE messages SET content = 'no entiendo este contenido' "
                    "WHERE role = 'user' AND conversation_id = :c",
                    c=room.conversation(student),
                )
        before = [
            one(cluster, own_database, f"SELECT count(*) FROM {table}") for table in ACTIVITY_TABLES
        ]

        response = client.get(f"{API}/subjects/{subject}/activity/signals", headers=headers)

        assert response.status_code == 200, response.text
        # not an empty answer: the role really read the question text
        assert [t["students_with_signal"] for t in response.json()["topics"]] == [5]
        assert before == [
            one(cluster, own_database, f"SELECT count(*) FROM {table}") for table in ACTIVITY_TABLES
        ]


def test_the_teacher_activity_route_reads_under_the_app_role_and_writes_nothing(
    cluster: Cluster, own_database: str
) -> None:
    with api(cluster, own_database, teacher_activity_enabled=True) as client:
        teacher, headers, _ = teacher_and_subject(cluster, own_database, client)
        room = Classroom(cluster.admin(own_database), students=5, teacher=uuid.UUID(teacher.id))
        for student in room.students:
            room.turn(student, at("2026-03-03"), "cited")
        before = [
            one(cluster, own_database, f"SELECT count(*) FROM {table}") for table in ACTIVITY_TABLES
        ]

        response = client.get(
            f"{API}/subjects/{room.subject}/activity",
            params={"start": "2026-03-02", "end": "2026-03-29"},
            headers=headers,
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["active_students"] == 5 and body["questions"][0]["count"] == 5
        after = [
            one(cluster, own_database, f"SELECT count(*) FROM {table}") for table in ACTIVITY_TABLES
        ]
        assert after == before  # the call reads under the least-privilege role and stores nothing


def test_explanation_preferences_are_written_read_and_deleted_under_the_app_role(
    cluster: Cluster, own_database: str
) -> None:
    """Change `student-learning-profile`: every statement of the table under the real grants."""
    admin = cluster.admin(own_database)
    teacher = insert_user(admin, "pref.teacher@example.com", UserRole.TEACHER)
    student = insert_user(admin, "pref.student@example.com", UserRole.STUDENT)
    other = insert_user(admin, "pref.other@example.com", UserRole.STUDENT)
    first, second = (
        insert_subject(admin, teacher.id, "One"),
        insert_subject(admin, teacher.id, "Two"),
    )
    for subject in (first, second):
        insert_enrollment(admin, subject, student.id)
    insert_enrollment(admin, first, other.id)

    def count(where: str = "true") -> int:
        sql = f"SELECT count(*) FROM student_subject_preferences WHERE {where}"
        return int(one(cluster, own_database, sql))

    with api(cluster, own_database, student_preferences_enabled=True) as client:
        heads = {}
        for person in (student, other):
            heads[person.email] = bearer(login_token(client, person.email, DEFAULT_PASSWORD))
            accepted = client.post(
                f"{API}/users/me/consent",
                json={"consent_version": CURRENT},
                headers=heads[person.email],
            )
            assert accepted.status_code == 200, accepted.text
        mine, theirs = heads[student.email], heads[other.email]

        created = client.put(
            f"{API}/subjects/{first}/preferences",
            json={"answer_length": "brief", "explanation_style": "with_examples"},
            headers=mine,
        )
        replaced = client.put(
            f"{API}/subjects/{first}/preferences", json={"answer_length": "detailed"}, headers=mine
        )
        client.put(
            f"{API}/subjects/{second}/preferences",
            json={"explanation_style": "step_by_step"},
            headers=mine,
        )
        client.put(
            f"{API}/subjects/{first}/preferences", json={"answer_length": "brief"}, headers=theirs
        )
        assert created.status_code == 200 and replaced.status_code == 200, replaced.text
        assert rows(
            cluster,
            own_database,
            "SELECT answer_length, explanation_style FROM student_subject_preferences "
            f"WHERE student_id = '{student.id}' AND subject_id = '{first}'",
        ) == [("detailed", None)]
        read = client.get(f"{API}/subjects/{first}/preferences", headers=mine)
        assert read.status_code == 200 and read.json()["answer_length"] == "detailed"
        assert count() == 3

        # the unenrolment deletes the row inside its savepoint, under the grant of DELETE
        teacher_headers = bearer(login_token(client, teacher.email, DEFAULT_PASSWORD))
        removed = client.delete(
            f"{API}/subjects/{first}/enrollments/{student.id}", headers=teacher_headers
        )
        assert removed.status_code == 204, removed.text
        assert count(f"student_id = '{student.id}' AND subject_id = '{first}'") == 0
        assert count(f"student_id = '{other.id}'") == 1

        assert (
            client.delete(f"{API}/subjects/{second}/preferences", headers=mine).status_code == 204
        )
        assert count(f"student_id = '{student.id}'") == 0
        client.put(
            f"{API}/subjects/{second}/preferences", json={"answer_length": "brief"}, headers=mine
        )
        assert client.delete(f"{API}/users/me/preferences", headers=mine).status_code == 204
        assert count(f"student_id = '{student.id}'") == 0
        assert count(f"student_id = '{other.id}'") == 1

    # switched off: the deletion routes keep working under the same grants
    with api(cluster, own_database) as client:
        theirs = bearer(login_token(client, other.email, DEFAULT_PASSWORD))
        assert client.get(f"{API}/subjects/{first}/preferences", headers=theirs).status_code == 404
        assert client.delete(f"{API}/users/me/preferences", headers=theirs).status_code == 204
        assert count() == 0


def test_the_usage_figures_are_read_under_the_app_role(cluster: Cluster, own_database: str) -> None:
    """Change `llm-usage-dashboard`: the column grant is enough, and the read writes nothing."""
    admin = insert_user(cluster.admin(own_database), "route.admin@example.com", UserRole.ADMIN)
    run(
        cluster.admin(own_database),
        "INSERT INTO llm_usage_events (id, occurred_at, model, backend, outcome, latency_ms) "
        "VALUES (gen_random_uuid(), date_trunc('hour', now()), 'm1', 'gemini', 'success', 40)",
    )

    with api(cluster, own_database, llm_usage_dashboard_enabled=True) as client:
        token = login_token(client, admin.email)
        response = client.get(f"{API}/admin/llm-usage", headers=bearer(token))

    assert response.status_code == 200, response.text
    assert response.json()["totals"]["calls"] == 1
    assert one(cluster, own_database, "SELECT count(*) FROM llm_usage_events") == 1


def test_quality_results_need_only_the_account_read(cluster: Cluster, own_database: str) -> None:
    """Change `ai-quality-dashboard`: the figures come from files; the role reads the account."""
    admin = insert_user(cluster.admin(own_database), "quality.admin@example.com", UserRole.ADMIN)

    with api(cluster, own_database, ai_quality_dashboard_enabled=True) as client:
        headers = bearer(login_token(client, admin.email))
        listing = client.get(f"{API}/admin/rag-quality/runs", headers=headers)
        first, second = [run["run_id"] for run in listing.json()["runs"]]
        detail = client.get(f"{API}/admin/rag-quality/runs/{first}", headers=headers)
        compared = client.get(
            f"{API}/admin/rag-quality/comparison",
            params={"baseline": first, "run": second},
            headers=headers,
        )

    assert [listing.status_code, detail.status_code, compared.status_code] == [200, 200, 200]


def test_published_practice_is_read_under_the_app_role(cluster: Cluster, own_database: str) -> None:
    """Change `student-practice-questions`: the two reads of a student under the real grants."""
    admin = cluster.admin(own_database)
    switches = {"practice_questions_enabled": True, "student_practice_enabled": True}
    student = insert_user(admin, "practice.student@example.com", UserRole.STUDENT)
    with api(cluster, own_database, **switches) as client:
        _, _, subject = teacher_and_subject(cluster, own_database, client)
        insert_enrollment(admin, subject, student.id)
        document = insert_document_row(admin, uuid.UUID(subject), "notes.md", "ready")
        insert_chunk_row(admin, document, uuid.UUID(subject))
        run(
            admin,
            "INSERT INTO practice_questions (subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision) "
            "VALUES (:s, :d, 'published', 'Q?', '{a,b,c,d}', 0, 'Because.', 1)",
            s=uuid.UUID(subject),
            d=document,
        )
        run(
            admin,
            "INSERT INTO practice_question_sources (question_id, chunk_id, page_number) "
            "SELECT q.id, c.id, c.page_number FROM practice_questions q "
            "JOIN document_chunks c ON c.document_id = q.document_id",
        )
        headers = bearer(login_token(client, student.email, DEFAULT_PASSWORD))
        accepted = client.post(
            f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers
        )
        assert accepted.status_code == 200, accepted.text

        listed = client.get(f"{API}/subjects/{subject}/practice", headers=headers)
        assert listed.status_code == 200, listed.text
        assert listed.json()["items"][0]["question_count"] == 1
        read = client.get(f"{API}/subjects/{subject}/practice/{document}", headers=headers)
        assert read.status_code == 200, read.text
        assert read.json()["items"][0]["sources"][0]["snippet"]


def test_practice_questions_are_written_and_deleted_under_the_app_role(
    cluster: Cluster, own_database: str
) -> None:
    switches = {"practice_questions_enabled": True, "llm_usage_metering_enabled": True}
    with api(cluster, own_database, **switches) as client:
        _, headers, subject = teacher_and_subject(cluster, own_database, client)
        admin = cluster.admin(own_database)
        document = insert_document_row(admin, uuid.UUID(subject), "notes.md", "ready")
        insert_chunk_row(admin, document, uuid.UUID(subject))

        generated = client.post(
            f"{API}/subjects/{subject}/documents/{document}/practice-questions",
            json={"count": 2},
            headers=headers,
        )
        assert generated.status_code == 201, generated.text
        question, other = (item["id"] for item in generated.json()["items"])
        assert one(cluster, own_database, "SELECT count(*) FROM practice_question_sources") == 2
        assert one(cluster, own_database, "SELECT purpose FROM llm_usage_events") == "practice"
        listed = client.get(
            f"{API}/subjects/{subject}/documents/{document}/practice-questions", headers=headers
        )
        assert listed.status_code == 200 and len(listed.json()["items"]) == 2

        published = client.post(
            f"{API}/subjects/{subject}/practice-questions/{question}/publish",
            json={"revision": 1},
            headers=headers,
        )
        assert published.status_code == 200, published.text
        withdrawn = client.post(
            f"{API}/subjects/{subject}/practice-questions/{question}/unpublish",
            json={"revision": 2},
            headers=headers,
        )
        assert withdrawn.status_code == 200, withdrawn.text
        edited = client.put(
            f"{API}/subjects/{subject}/practice-questions/{question}",
            json={
                "revision": 3,
                "text": "Edited?",
                "options": ["a", "b", "c", "d"],
                "correct_option": 1,
                "explanation": "Edited.",
            },
            headers=headers,
        )
        assert edited.status_code == 200, edited.text
        assert one(
            cluster, own_database, "SELECT text FROM practice_questions WHERE revision = 4"
        ) == ("Edited?")
        removed = client.delete(
            f"{API}/subjects/{subject}/practice-questions/{question}",
            params={"revision": 4},
            headers=headers,
        )
        assert removed.status_code == 204, removed.text
        assert rows(cluster, own_database, "SELECT id::text FROM practice_questions") == [(other,)]

        deleted = client.delete(f"{API}/subjects/{subject}/documents/{document}", headers=headers)
        assert deleted.status_code == 204, deleted.text
        assert one(cluster, own_database, "SELECT count(*) FROM practice_questions") == 0


def test_saved_practice_is_written_and_deleted_under_the_app_role(
    cluster: Cluster, own_database: str
) -> None:
    """Change `practice-assessment`: save, the limit, read and delete under the real grants."""
    admin = cluster.admin(own_database)
    switches = {
        "practice_questions_enabled": True,
        "student_practice_enabled": True,
        "practice_history_enabled": True,
    }
    student = insert_user(admin, "history.student@example.com", UserRole.STUDENT)
    with api(cluster, own_database, **switches) as client:
        _, _, subject = teacher_and_subject(cluster, own_database, client)
        insert_enrollment(admin, subject, student.id)
        document = insert_document_row(admin, uuid.UUID(subject), "notes.md", "ready")
        question = uuid.uuid4()
        run(
            admin,
            "INSERT INTO practice_questions (id, subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision) "
            "VALUES (:q, :s, :d, 'published', 'Q?', '{a,b,c,d}', 0, 'Because.', 1)",
            q=question,
            s=uuid.UUID(subject),
            d=document,
        )
        headers = bearer(login_token(client, student.email, DEFAULT_PASSWORD))
        client.post(f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers)

        def save() -> str:
            saved = client.post(
                f"{API}/subjects/{subject}/practice/{document}/attempts",
                json={
                    "attempt_key": str(uuid.uuid4()),
                    "answers": [
                        {"question_id": str(question), "revision": 1, "selected_option": 0}
                    ],
                },
                headers=headers,
            )
            assert saved.status_code == 201, saved.text
            return str(saved.json()["attempt"]["id"])

        def kept() -> object:
            return one(cluster, own_database, "SELECT count(*) FROM practice_attempt_answers")

        attempt = save()
        assert kept() == 1
        listed = client.get(f"{API}/subjects/{subject}/practice-history", headers=headers)
        assert listed.status_code == 200, listed.text
        read = client.get(f"{API}/subjects/{subject}/practice-history/{attempt}", headers=headers)
        assert read.status_code == 200, read.text
        figures = client.get(f"{API}/subjects/{subject}/practice-progress", headers=headers)
        assert figures.status_code == 200, figures.text
        one_gone = client.delete(
            f"{API}/subjects/{subject}/practice-history/{attempt}", headers=headers
        )
        assert one_gone.status_code == 204, one_gone.text
        assert kept() == 0
        save()
        all_of_subject = client.delete(
            f"{API}/subjects/{subject}/practice-history", headers=headers
        )
        assert all_of_subject.status_code == 204, all_of_subject.text
        assert kept() == 0
        save()
        removed = client.delete(f"{API}/users/me/practice-history", headers=headers)
        assert removed.status_code == 204, removed.text
        assert kept() == 0

    assert one(cluster, own_database, "SELECT count(*) FROM practice_attempt_answers") == 0


def test_learning_progress_is_read_under_the_app_role(cluster: Cluster, own_database: str) -> None:
    """Change `student-learning-progress`: the two derived readings under the real grants."""
    admin = cluster.admin(own_database)
    switches = {
        "practice_questions_enabled": True,
        "student_practice_enabled": True,
        "practice_history_enabled": True,
        "learning_progress_enabled": True,
    }
    student = insert_user(admin, "progress.student@example.com", UserRole.STUDENT)
    with api(cluster, own_database, **switches) as client:
        _, _, subject = teacher_and_subject(cluster, own_database, client)
        insert_enrollment(admin, subject, student.id)
        document = insert_document_row(admin, uuid.UUID(subject), "notes.md", "ready")
        question = uuid.uuid4()
        run(
            admin,
            "INSERT INTO practice_questions (id, subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision) "
            "VALUES (:q, :s, :d, 'published', 'Q?', '{a,b,c,d}', 0, 'Because.', 1)",
            q=question,
            s=uuid.UUID(subject),
            d=document,
        )
        headers = bearer(login_token(client, student.email, DEFAULT_PASSWORD))
        client.post(f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers)
        saved = client.post(
            f"{API}/subjects/{subject}/practice/{document}/attempts",
            json={
                "attempt_key": str(uuid.uuid4()),
                "answers": [{"question_id": str(question), "revision": 1, "selected_option": 0}],
            },
            headers=headers,
        )
        assert saved.status_code == 201, saved.text
        before = one(cluster, own_database, "SELECT count(*) FROM practice_attempt_answers")

        evolution = client.get(
            f"{API}/subjects/{subject}/practice-evolution/{document}", headers=headers
        )
        assert evolution.status_code == 200, evolution.text
        assert evolution.json()["coverage"] == {"answered": 1, "published": 1}
        assert evolution.json()["points"][0]["cumulative_percent"] == 100
        overview = client.get(f"{API}/users/me/practice-overview", headers=headers)
        assert overview.status_code == 200, overview.text
        assert overview.json()["total"] == 1
        assert overview.json()["items"][0]["subject_id"] == subject

    assert one(cluster, own_database, "SELECT count(*) FROM practice_attempt_answers") == before


def test_practice_recommendations_are_read_under_the_app_role(
    cluster: Cluster, own_database: str
) -> None:
    """Change `adaptive-learning-recommendations`: the derived reading under the real grants."""
    admin = cluster.admin(own_database)
    switches = {
        "practice_questions_enabled": True,
        "student_practice_enabled": True,
        "practice_history_enabled": True,
        "learning_progress_enabled": True,
        "adaptive_recommendations_enabled": True,
    }
    student = insert_user(admin, "recommend.student@example.com", UserRole.STUDENT)
    with api(cluster, own_database, **switches) as client:
        _, _, subject = teacher_and_subject(cluster, own_database, client)
        insert_enrollment(admin, subject, student.id)
        document = insert_document_row(admin, uuid.UUID(subject), "notes.md", "ready")
        question = uuid.uuid4()
        other = uuid.uuid4()
        for identifier in (question, other):
            run(
                admin,
                "INSERT INTO practice_questions (id, subject_id, document_id, state, text, "
                "options, correct_option, explanation, revision) "
                "VALUES (:q, :s, :d, 'published', 'Q?', '{a,b,c,d}', 0, 'Because.', 1)",
                q=identifier,
                s=uuid.UUID(subject),
                d=document,
            )
        headers = bearer(login_token(client, student.email, DEFAULT_PASSWORD))
        client.post(f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers)
        saved = client.post(
            f"{API}/subjects/{subject}/practice/{document}/attempts",
            json={
                "attempt_key": str(uuid.uuid4()),
                "answers": [{"question_id": str(question), "revision": 1, "selected_option": 1}],
            },
            headers=headers,
        )
        assert saved.status_code == 201, saved.text
        before = one(cluster, own_database, "SELECT count(*) FROM practice_attempt_answers")

        read = client.get(f"{API}/subjects/{subject}/practice-recommendations", headers=headers)

        assert read.status_code == 200, read.text
        kinds = [(item["kind"], item["answered"]) for item in read.json()["items"]]
        assert kinds == [("look", 1), ("continue", 1)]

    assert one(cluster, own_database, "SELECT count(*) FROM practice_attempt_answers") == before
