"""What an enrolled student reads of the published questions (change `student-practice-questions`).

Fictitious data only and no real model. Both switches are off by default.
"""

import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.models.user import UserRole
from tests.integration.helpers import (
    MakeUser,
    TestUser,
    bearer,
    build_app,
    insert_enrollment,
    insert_subject,
    login_token,
)
from tests.sql_support import insert_chunk, insert_document, run, scalar

API = "/api/v1"
ON = {"practice_questions_enabled": True, "student_practice_enabled": True}
CURRENT = Settings.model_fields["privacy_policy_version"].default


@dataclass
class World:
    url: str
    teacher: TestUser
    student: TestUser
    subject: uuid.UUID
    document: uuid.UUID
    chunks: list[uuid.UUID]

    @property
    def documents_path(self) -> str:
        return f"{API}/subjects/{self.subject}/practice"

    @property
    def questions_path(self) -> str:
        return f"{self.documents_path}/{self.document}"


def make_document(url: str, subject: uuid.UUID, name: str = "apunte.pdf") -> uuid.UUID:
    return insert_document(url, subject, name, "ready")


def chunk_ids(url: str, document: uuid.UUID, subject: uuid.UUID) -> list[uuid.UUID]:
    ids: list[uuid.UUID] = []
    for index, (page, content) in enumerate(((2, "x" * 400), (5, "page five"))):
        insert_chunk(url, document, subject, chunk_index=index, page_number=page, content=content)
        found = scalar(
            url,
            "SELECT id FROM document_chunks WHERE document_id = :d AND chunk_index = :i",
            d=document,
            i=index,
        )
        assert isinstance(found, uuid.UUID)
        ids.append(found)
    return ids


def add_question(
    world: World,
    text: str,
    state: str = "published",
    *,
    document: uuid.UUID | None = None,
    topic: str | None = None,
    sources: tuple[int, ...] = (0,),
) -> uuid.UUID:
    question = uuid.uuid4()
    run(
        world.url,
        "INSERT INTO practice_questions (id, subject_id, document_id, state, text, options, "
        "correct_option, explanation, revision, topic_title, topic_start_page, topic_end_page) "
        "VALUES (:id, :s, :d, :state, :text, '{a,b,c,d}', 2, 'Because.', 1, "
        ":title, :start, :end)",
        id=question,
        s=world.subject,
        d=document or world.document,
        state=state,
        text=text,
        title=topic,
        start=None if topic is None else 1,
        end=None if topic is None else 9,
    )
    for index in sources:
        run(
            world.url,
            "INSERT INTO practice_question_sources (question_id, chunk_id, page_number) "
            "SELECT :q, id, page_number FROM document_chunks WHERE id = :c",
            q=question,
            c=world.chunks[index],
        )
    return question


@pytest.fixture
def world(clean_db: str, make_user: MakeUser) -> World:
    teacher = make_user("teacher-practice@example.com", UserRole.TEACHER)
    student = make_user("student-practice@example.com", UserRole.STUDENT)
    subject = uuid.UUID(insert_subject(clean_db, teacher.id, "Fictitious databases"))
    insert_enrollment(clean_db, str(subject), student.id)
    document = make_document(clean_db, subject)
    return World(
        clean_db, teacher, student, subject, document, chunk_ids(clean_db, document, subject)
    )


@pytest.fixture
def client(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db, **ON), raise_server_exceptions=False) as test_client:
        yield test_client


def auth(client: TestClient, user: TestUser) -> dict[str, str]:
    return bearer(login_token(client, user.email, user.password))


def consented(client: TestClient, user: TestUser) -> dict[str, str]:
    headers = auth(client, user)
    accepted = client.post(
        f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers
    )
    assert accepted.status_code == 200, accepted.text
    return headers


def both(client: TestClient, world: World, headers: dict[str, str]) -> list[Any]:
    return [
        client.get(world.documents_path, headers=headers),
        client.get(world.questions_path, headers=headers),
    ]


def test_only_published_questions_are_listed_and_read(client: TestClient, world: World) -> None:
    first = add_question(world, "First?", topic="Joins", sources=(1, 0))
    second = add_question(world, "Second?")
    add_question(world, "Draft secret?", "draft")
    only_drafts = make_document(world.url, world.subject, "borradores.pdf")
    add_question(world, "Other draft?", "draft", document=only_drafts, sources=())
    headers = consented(client, world.student)

    listed = client.get(world.documents_path, headers=headers)
    read = client.get(world.questions_path, headers=headers)

    assert listed.json() == {
        "items": [
            {"document_id": str(world.document), "filename": "apunte.pdf", "question_count": 2}
        ]
    }
    assert read.status_code == 200, read.text
    assert read.json() == {
        "filename": "apunte.pdf",
        "items": [
            {
                "id": str(first),
                "revision": 1,
                "text": "First?",
                "options": ["a", "b", "c", "d"],
                "correct_option": 2,
                "explanation": "Because.",
                "topic": {"title": "Joins", "start_page": 1, "end_page": 9},
                "sources": [
                    {"page_number": 2, "snippet": "x" * 300},
                    {"page_number": 5, "snippet": "page five"},
                ],
            },
            {
                "id": str(second),
                "revision": 1,
                "text": "Second?",
                "options": ["a", "b", "c", "d"],
                "correct_option": 2,
                "explanation": "Because.",
                "topic": None,
                "sources": [{"page_number": 2, "snippet": "x" * 300}],
            },
        ],
    }
    assert client.get(f"{world.documents_path}/{only_drafts}", headers=headers).status_code == 404


def test_a_question_withdrawn_or_deleted_is_no_longer_read(
    client: TestClient, world: World
) -> None:
    question = add_question(world, "Withdrawn?")
    headers = consented(client, world.student)
    assert client.get(world.questions_path, headers=headers).status_code == 200

    run(world.url, "UPDATE practice_questions SET state = 'draft' WHERE id = :q", q=question)

    assert client.get(world.documents_path, headers=headers).json() == {"items": []}
    assert client.get(world.questions_path, headers=headers).status_code == 404

    run(world.url, "UPDATE practice_questions SET state = 'published' WHERE id = :q", q=question)
    run(world.url, "DELETE FROM documents WHERE id = :d", d=world.document)

    assert client.get(world.documents_path, headers=headers).json() == {"items": []}
    assert client.get(world.questions_path, headers=headers).status_code == 404


def test_only_an_enrolled_student_reaches_a_subject(
    client: TestClient, world: World, make_user: MakeUser
) -> None:
    add_question(world, "Private?")
    outsider = make_user("outsider-practice@example.com", UserRole.STUDENT)
    stranger = consented(client, outsider)
    headers = consented(client, world.student)
    other = uuid.UUID(insert_subject(world.url, world.teacher.id, "Another subject"))
    insert_enrollment(world.url, str(other), world.student.id)
    crossed = f"{API}/subjects/{other}/practice/{world.document}"

    assert [r.status_code for r in both(client, world, stranger)] == [404, 404]
    assert client.get(crossed, headers=headers).status_code == 404
    for path in (
        f"{API}/subjects/{uuid.uuid4()}/practice",
        f"{API}/subjects/not-a-uuid/practice",
        f"{world.documents_path}/{uuid.uuid4()}",
        f"{world.documents_path}/not-a-uuid",
    ):
        assert client.get(path, headers=headers).status_code == 404, path

    run(world.url, "DELETE FROM enrollments WHERE student_id = :s", s=world.student.id)

    assert [r.status_code for r in both(client, world, headers)] == [404, 404]


def test_the_current_consent_is_required(client: TestClient, world: World) -> None:
    add_question(world, "Gated?")
    headers = auth(client, world.student)

    def codes() -> list[tuple[int, str]]:
        return [(r.status_code, r.json()["code"]) for r in both(client, world, headers)]

    refused = [(403, "CONSENT_REQUIRED")] * 2
    assert codes() == refused

    client.post(f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers)
    assert [r.status_code for r in both(client, world, headers)] == [200, 200]

    run(
        world.url,
        "UPDATE users SET consent_version = '2025-01-v0' WHERE id = :u",
        u=world.student.id,
    )
    assert codes() == refused

    client.post(f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers)
    withdrawn = client.delete(f"{API}/users/me/consent", headers=headers)
    assert withdrawn.status_code in (200, 204), withdrawn.text
    assert codes() == refused


def test_other_roles_and_anonymous_are_refused(
    client: TestClient, world: World, make_user: MakeUser
) -> None:
    admin = make_user("admin-practice@example.com", UserRole.ADMIN)

    assert [r.status_code for r in both(client, world, {})] == [401, 401]
    assert [r.status_code for r in both(client, world, auth(client, world.teacher))] == [403, 403]
    assert [r.status_code for r in both(client, world, auth(client, admin))] == [403, 403]


def test_what_the_teacher_unpublishes_or_edits_is_withdrawn(
    client: TestClient, world: World
) -> None:
    unpublished = add_question(world, "Unpublished?")
    edited = add_question(world, "Edited?")
    student = consented(client, world.student)
    teacher = auth(client, world.teacher)
    bank = f"{API}/subjects/{world.subject}/practice-questions"

    first = client.post(f"{bank}/{unpublished}/unpublish", json={"revision": 1}, headers=teacher)
    assert first.status_code == 200, first.text
    body = {
        "revision": 1,
        "text": "Changed?",
        "options": ["w", "x", "y", "z"],
        "correct_option": 1,
        "explanation": "Changed.",
    }
    second = client.put(f"{bank}/{edited}", json=body, headers=teacher)
    assert second.status_code == 200, second.text

    assert client.get(world.documents_path, headers=student).json() == {"items": []}
    assert client.get(world.questions_path, headers=student).status_code == 404


@pytest.mark.parametrize(
    "switches",
    [
        {},
        {"practice_questions_enabled": True},
        {"student_practice_enabled": True},
    ],
)
def test_it_is_off_unless_both_switches_are_on(
    world: World, make_user: MakeUser, switches: dict[str, bool]
) -> None:
    add_question(world, "Hidden?")
    with TestClient(build_app(world.url, **switches), raise_server_exceptions=False) as client:
        headers = auth(client, world.student)

        # Before the consent: the capability that is off says nothing about the account.
        assert [r.status_code for r in both(client, world, headers)] == [404, 404]
        assert [r.status_code for r in both(client, world, {})] == [401, 401]
        teacher = auth(client, world.teacher)
        assert [r.status_code for r in both(client, world, teacher)] == [403, 403]
        admin = make_user("admin-off@example.com", UserRole.ADMIN)
        assert [r.status_code for r in both(client, world, auth(client, admin))] == [403, 403]
