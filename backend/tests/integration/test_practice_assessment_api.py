"""Saving, reading and deleting a student's own practice (change `practice-assessment`).

Fictitious data only and no real model. The three switches are off by default.
"""

import logging
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient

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
from tests.integration.test_student_practice_api import (
    API,
    CURRENT,
    World,
    add_question,
    make_document,
    world,
)
from tests.sql_support import count, run, scalar

__all__ = ["world"]

ON = {
    "practice_questions_enabled": True,
    "student_practice_enabled": True,
    "practice_history_enabled": True,
    "practice_save_rate_limit": "1000/minute",
}


def consent(client: TestClient, headers: dict[str, str]) -> None:
    accepted = client.post(
        f"{API}/users/me/consent", json={"consent_version": CURRENT}, headers=headers
    )
    assert accepted.status_code == 200, accepted.text


class Student:
    """A signed-in student of the world's subject."""

    def __init__(self, client: TestClient, world: World, user: TestUser) -> None:
        self.client = client
        self.world = world
        self.user = user
        self.headers = bearer(login_token(client, user.email))

    @property
    def base(self) -> str:
        return f"{API}/subjects/{self.world.subject}"

    def save(
        self,
        answers: list[tuple[uuid.UUID, int]] | list[dict[str, Any]],
        key: uuid.UUID | None = None,
        document: uuid.UUID | None = None,
    ) -> Any:
        items = [
            a
            if isinstance(a, dict)
            else {"question_id": str(a[0]), "revision": 1, "selected_option": a[1]}
            for a in answers
        ]
        return self.client.post(
            f"{self.base}/practice/{document or self.world.document}/attempts",
            json={"attempt_key": str(key or uuid.uuid4()), "answers": items},
            headers=self.headers,
        )

    def get(self, path: str) -> Any:
        return self.client.get(f"{self.base}/{path}", headers=self.headers)

    def delete(self, path: str) -> Any:
        return self.client.delete(f"{self.base}/{path}", headers=self.headers)


@pytest.fixture
def client(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db, **ON), raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def student(client: TestClient, world: World) -> Student:
    signed = Student(client, world, world.student)
    consent(client, signed.headers)
    return signed


def other_student(
    client: TestClient, world: World, make_user: MakeUser, email: str = "other-pa@example.com"
) -> Student:
    user = make_user(email, UserRole.STUDENT)
    insert_enrollment(world.url, str(world.subject), user.id)
    signed = Student(client, world, user)
    consent(client, signed.headers)
    return signed


def three(world: World) -> list[uuid.UUID]:
    # `add_question` makes option 2 the correct one.
    return [add_question(world, f"Question {n}?", topic="Keys") for n in range(3)]


def stored(world: World) -> tuple[int, int]:
    return count(world.url, "practice_attempts"), count(world.url, "practice_attempt_answers")


def test_the_server_grades_and_stores(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)

    response = student.save([(q1, 2), (q2, 0), (q3, 2)])

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["skipped"] == 0 and body["removed_oldest"] is False
    attempt = body["attempt"]
    assert (attempt["answered"], attempt["correct"], attempt["percent"]) == (3, 2, 67)
    assert attempt["filename"] == "apunte.pdf"
    assert stored(world) == (1, 3)
    assert scalar(world.url, "SELECT policy_version FROM practice_attempts") == CURRENT


@pytest.mark.parametrize(
    "extra",
    [{"is_correct": True}, {"score": 3}],
)
def test_a_claimed_result_is_refused(student: Student, world: World, extra: dict[str, Any]) -> None:
    q1 = three(world)[0]

    response = student.save(
        [{"question_id": str(q1), "revision": 1, "selected_option": 0, **extra}]
    )

    assert response.status_code == 422
    assert stored(world) == (0, 0)


@pytest.mark.parametrize("case", ["empty", "too many", "repeated", "option", "bad id"])
def test_invalid_submissions_store_nothing(student: Student, world: World, case: str) -> None:
    q1 = three(world)[0]
    answers: dict[str, list[dict[str, Any]]] = {
        "empty": [],
        "too many": [
            {"question_id": str(uuid.uuid4()), "revision": 1, "selected_option": 0}
            for _ in range(101)
        ],
        "repeated": [{"question_id": str(q1), "revision": 1, "selected_option": 0}] * 2,
        "option": [{"question_id": str(q1), "revision": 1, "selected_option": 4}],
        "bad id": [{"question_id": "x\u0000", "revision": 1, "selected_option": 0}],
    }

    response = student.save(answers[case])

    assert response.status_code == 422, response.text
    assert stored(world) == (0, 0)


def test_changed_and_foreign_questions_are_skipped(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)
    elsewhere = make_document(world.url, world.subject, "otro.pdf")
    foreign = add_question(world, "Elsewhere?", document=elsewhere, sources=())
    run(world.url, "UPDATE practice_questions SET revision = 2 WHERE id = :q", q=q2)
    run(world.url, "UPDATE practice_questions SET state = 'draft' WHERE id = :q", q=q3)

    response = student.save([(q1, 2), (q2, 2), (q3, 2), (foreign, 2), (uuid.uuid4(), 2)])

    assert response.status_code == 201, response.text
    assert response.json()["skipped"] == 4
    assert stored(world) == (1, 1)


def test_nothing_that_counts_is_a_conflict(student: Student, world: World) -> None:
    add_question(world, "Still here?")

    response = student.save([(uuid.uuid4(), 0)])

    assert response.status_code == 409
    assert response.json()["code"] == "CONFLICT"
    assert stored(world) == (0, 0)


def test_a_repeated_submission_stores_once(student: Student, world: World) -> None:
    q1, q2, _ = three(world)
    key = uuid.uuid4()

    first = student.save([(q1, 2), (q2, 2)], key)
    run(world.url, "UPDATE practice_questions SET revision = 2 WHERE id = :q", q=q2)
    again = student.save([(q1, 2), (q2, 2)], key)

    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json()["attempt"] == first.json()["attempt"]
    assert again.json()["skipped"] == 0
    assert stored(world) == (1, 2)


def test_simultaneous_retries_store_once(student: Student, world: World) -> None:
    q1 = three(world)[0]
    key = uuid.uuid4()

    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = sorted(pool.map(lambda _: student.save([(q1, 2)], key).status_code, range(4)))

    assert codes == [200, 200, 200, 201]
    assert stored(world) == (1, 1)


def test_a_key_of_another_document_is_a_conflict(student: Student, world: World) -> None:
    q1 = three(world)[0]
    elsewhere = make_document(world.url, world.subject, "otro.pdf")
    other = add_question(world, "Elsewhere?", document=elsewhere, sources=())
    key = uuid.uuid4()
    assert student.save([(q1, 2)], key).status_code == 201

    response = student.save([(other, 2)], key, document=elsewhere)

    assert response.status_code == 409
    assert stored(world) == (1, 1)


def test_the_fifty_first_attempt_removes_the_oldest(student: Student, world: World) -> None:
    q1 = three(world)[0]
    first_key = uuid.uuid4()
    first = student.save([(q1, 2)], first_key).json()["attempt"]["id"]
    for _ in range(49):
        assert student.save([(q1, 2)]).json()["removed_oldest"] is False

    response = student.save([(q1, 0)])

    assert response.status_code == 201
    assert response.json()["removed_oldest"] is True
    assert count(world.url, "practice_attempts") == 50
    assert count(world.url, "practice_attempts", "id = :i", i=uuid.UUID(first)) == 0


def test_a_retry_at_the_limit_removes_nothing(student: Student, world: World) -> None:
    q1 = three(world)[0]
    key = uuid.uuid4()
    for index in range(50):
        student.save([(q1, 2)], key if index == 0 else None)

    response = student.save([(q1, 2)], key)

    assert response.status_code == 200
    assert response.json()["removed_oldest"] is False
    assert count(world.url, "practice_attempts") == 50


def test_saving_is_rate_limited_per_student(clean_db: str, world: World) -> None:
    q1 = three(world)[0]
    app = build_app(clean_db, **{**ON, "practice_save_rate_limit": "1/minute"})
    with TestClient(app, raise_server_exceptions=False) as client:
        signed = Student(client, world, world.student)
        consent(client, signed.headers)

        assert signed.save([(q1, 2)]).status_code == 201
        assert signed.save([(q1, 2)]).status_code == 429


def test_history_is_newest_first_and_paginated(student: Student, world: World) -> None:
    q1, q2, _ = three(world)
    student.save([(q1, 0)])
    student.save([(q1, 2), (q2, 2)])

    page = student.get("practice-history?limit=1").json()

    assert page["total"] == 2
    assert [(i["answered"], i["correct"]) for i in page["items"]] == [(2, 2)]
    assert student.get("practice-history?limit=1&offset=1").json()["items"][0]["correct"] == 0
    for query in ("limit=0", "limit=101", "offset=-1"):
        assert student.get(f"practice-history?{query}").status_code == 422


def test_a_stored_result_never_changes(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)
    attempt = student.save([(q1, 2), (q2, 2), (q3, 0)]).json()["attempt"]["id"]
    before = student.get("practice-progress").json()

    run(
        world.url,
        "UPDATE practice_questions SET correct_option = 1, revision = 2 WHERE id = :q",
        q=q1,
    )
    run(world.url, "UPDATE practice_questions SET state = 'draft' WHERE id = :q", q=q2)
    run(world.url, "DELETE FROM practice_questions WHERE id = :q", q=q3)

    detail = student.get(f"practice-history/{attempt}").json()
    assert (detail["correct"], detail["answered"]) == (2, 3)
    assert [a["is_correct"] for a in detail["answers"]] == [True, True, False]
    assert [a["question"] for a in detail["answers"]] == [None, None, None]
    assert [a["topic"]["title"] for a in detail["answers"]] == ["Keys"] * 3
    assert student.get("practice-progress").json() == before


def test_the_detail_shows_an_unchanged_question(student: Student, world: World) -> None:
    q1 = three(world)[0]
    attempt = student.save([(q1, 0)]).json()["attempt"]["id"]

    answer = student.get(f"practice-history/{attempt}").json()["answers"][0]

    assert answer["question"] == {
        "text": "Question 0?",
        "options": ["a", "b", "c", "d"],
        "correct_option": 2,
        "explanation": "Because.",
    }
    assert answer["selected_option"] == 0


def test_cumulative_figures_use_the_latest_answer(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 0), (q2, 0), (q3, 0)])
    student.save([(q1, 2)])

    figures = student.get("practice-progress").json()

    assert figures["attempts"] == 2
    assert figures["subject"] == {"answered": 3, "correct": 1, "percent": 33}
    assert figures["topics"] == [
        {
            "document_id": str(world.document),
            "filename": "apunte.pdf",
            "title": "Keys",
            "answered": 3,
            "correct": 1,
            "percent": 33,
            "suggestion": "reinforce",
            "few": False,
        }
    ]


def test_another_student_reaches_nothing(
    client: TestClient, student: Student, world: World, make_user: MakeUser
) -> None:
    q1 = three(world)[0]
    attempt = student.save([(q1, 2)]).json()["attempt"]["id"]
    other = other_student(client, world, make_user)

    assert other.get(f"practice-history/{attempt}").status_code == 404
    assert other.delete(f"practice-history/{attempt}").status_code == 404
    assert other.get("practice-history").json() == {"items": [], "total": 0}
    assert other.get("practice-progress").json()["attempts"] == 0
    assert other.delete("practice-history").status_code == 204
    assert (
        client.delete(f"{API}/users/me/practice-history", headers=other.headers).status_code == 204
    )
    assert stored(world) == (1, 1)


def test_unknown_and_malformed_identifiers_are_one_404(student: Student, world: World) -> None:
    three(world)
    for path in (f"practice-history/{uuid.uuid4()}", "practice-history/nope"):
        assert student.get(path).status_code == 404
        assert student.delete(path).status_code == 404
    response = student.save([(uuid.uuid4(), 0)], document=uuid.uuid4())
    assert response.status_code == 404
    foreign = student.client.get(
        f"{API}/subjects/{uuid.uuid4()}/practice-history", headers=student.headers
    )
    assert foreign.status_code == 404


def test_without_enrolment_nothing_is_read_but_all_can_be_deleted(
    student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    run(world.url, "DELETE FROM enrollments WHERE student_id = :s", s=world.student.id)

    assert student.get("practice-history").status_code == 404
    assert student.get("practice-progress").status_code == 404
    assert student.save([(q1, 2)]).status_code == 404
    assert stored(world) == (1, 1)

    insert_enrollment(world.url, str(world.subject), world.student.id)
    assert student.get("practice-history").json()["total"] == 1
    run(world.url, "DELETE FROM enrollments WHERE student_id = :s", s=world.student.id)
    assert student.delete("practice-history").status_code == 204
    assert stored(world) == (0, 0)


def test_consent_is_needed_to_save_and_not_to_read_or_delete(
    client: TestClient, student: Student, world: World
) -> None:
    q1 = three(world)[0]
    attempt = student.save([(q1, 2)]).json()["attempt"]["id"]
    assert client.delete(f"{API}/users/me/consent", headers=student.headers).status_code == 200

    refused = student.save([(q1, 2)])

    assert refused.status_code == 403
    assert refused.json()["code"] == "CONSENT_REQUIRED"
    assert student.get("practice-history").status_code == 200
    assert student.get(f"practice-history/{attempt}").status_code == 200
    assert student.delete(f"practice-history/{attempt}").status_code == 204
    assert stored(world) == (0, 0)


@pytest.mark.parametrize(
    "switches",
    [
        {},
        {"practice_questions_enabled": True, "student_practice_enabled": True},
        {"practice_questions_enabled": True, "practice_history_enabled": True},
        {"student_practice_enabled": True, "practice_history_enabled": True},
    ],
)
def test_with_a_switch_off_only_deleting_works(
    clean_db: str, world: World, switches: dict[str, bool]
) -> None:
    three(world)
    run(
        world.url,
        "INSERT INTO practice_attempts (student_id, subject_id, document_id, attempt_key, "
        "policy_version) VALUES (:s, :u, :d, gen_random_uuid(), 'x')",
        s=world.student.id,
        u=world.subject,
        d=world.document,
    )
    with TestClient(build_app(clean_db, **switches), raise_server_exceptions=False) as client:
        signed = Student(client, world, world.student)
        consent(client, signed.headers)
        assert signed.save([(uuid.uuid4(), 0)]).status_code == 404
        assert signed.get("practice-history").status_code == 404
        assert signed.get("practice-progress").status_code == 404

        assert signed.delete("practice-history").status_code == 204
        assert stored(world) == (0, 0)


@pytest.mark.parametrize("on", [False, True])
def test_other_roles_are_refused(
    clean_db: str, world: World, make_user: MakeUser, on: bool
) -> None:
    admin = make_user("admin-pa@example.com", UserRole.ADMIN)
    base = f"{API}/subjects/{world.subject}"
    routes = [
        ("post", f"{base}/practice/{world.document}/attempts"),
        ("get", f"{base}/practice-history"),
        ("get", f"{base}/practice-history/{uuid.uuid4()}"),
        ("get", f"{base}/practice-progress"),
        ("delete", f"{base}/practice-history"),
        ("delete", f"{base}/practice-history/{uuid.uuid4()}"),
        ("delete", f"{API}/users/me/practice-history"),
    ]
    with TestClient(build_app(clean_db, **(ON if on else {})), raise_server_exceptions=False) as c:
        for method, path in routes:
            assert c.request(method, path).status_code == 401, path
        for user in (world.teacher, admin):
            headers = bearer(login_token(c, user.email))
            for method, path in routes:
                assert c.request(method, path, headers=headers).status_code == 403, path


def test_deleting_the_document_or_the_account_removes_the_attempts(
    client: TestClient, student: Student, world: World, make_user: MakeUser
) -> None:
    q1 = three(world)[0]
    other = other_student(client, world, make_user)
    student.save([(q1, 2)])
    other.save([(q1, 2)])

    removed = client.request(
        "DELETE",
        f"{API}/users/me",
        json={"password": student.user.password},
        headers=student.headers,
    )
    assert removed.status_code == 204, removed.text
    assert stored(world) == (1, 1)

    run(world.url, "DELETE FROM documents WHERE id = :d", d=world.document)
    assert stored(world) == (0, 0)


def test_another_subject_starts_empty_and_delete_all_reaches_every_one(
    client: TestClient, student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    second = uuid.UUID(insert_subject(world.url, world.teacher.id, "Second subject"))
    insert_enrollment(world.url, str(second), world.student.id)

    assert client.get(
        f"{API}/subjects/{second}/practice-history", headers=student.headers
    ).json() == {"items": [], "total": 0}
    assert (
        client.delete(f"{API}/users/me/practice-history", headers=student.headers).status_code
        == 204
    )
    assert stored(world) == (0, 0)


def test_no_log_line_holds_an_option_or_a_score(
    student: Student, world: World, caplog: pytest.LogCaptureFixture
) -> None:
    q1 = three(world)[0]
    with caplog.at_level(logging.DEBUG, logger="app"):
        attempt = student.save([(q1, 2)]).json()["attempt"]["id"]
        student.get(f"practice-history/{attempt}")
        student.get("practice-progress")
        student.delete(f"practice-history/{attempt}")

    messages = [r.getMessage() for r in caplog.records if r.name.startswith("app.")]
    assert any(attempt in m for m in messages)
    for message in messages:
        for word in ("option", "correct", "score", "percent", "Question 0", str(q1)):
            assert word not in message


# ---- isolation between subjects and documents -----------------------------------------------


def second_subject(world: World) -> World:
    """Another subject of the same teacher, with the same student enrolled and one document."""
    subject = uuid.UUID(insert_subject(world.url, world.teacher.id, "Second subject"))
    insert_enrollment(world.url, str(subject), world.student.id)
    document = make_document(world.url, subject, "segundo.pdf")
    return World(world.url, world.teacher, world.student, subject, document, [])


def test_reading_and_deleting_stay_inside_their_subject(
    client: TestClient, student: Student, world: World
) -> None:
    other = second_subject(world)
    elsewhere = Student(client, other, world.student)
    mine = student.save([(three(world)[0], 2)]).json()["attempt"]["id"]
    theirs_question = add_question(other, "Second?", sources=())
    theirs = elsewhere.save([(theirs_question, 0)]).json()["attempt"]["id"]

    assert [i["id"] for i in student.get("practice-history").json()["items"]] == [mine]
    assert student.get("practice-history").json()["total"] == 1
    assert student.get(f"practice-history/{theirs}").status_code == 404
    assert student.delete(f"practice-history/{theirs}").status_code == 404
    figures = student.get("practice-progress").json()
    assert figures["attempts"] == 1
    assert figures["subject"] == {"answered": 1, "correct": 1, "percent": 100}

    assert student.delete("practice-history").status_code == 204
    assert elsewhere.get("practice-history").json()["total"] == 1
    assert stored(world) == (1, 1)


def test_the_limit_is_counted_per_document(
    student: Student, world: World, caplog: pytest.LogCaptureFixture
) -> None:
    q1 = three(world)[0]
    other_document = make_document(world.url, world.subject, "otro.pdf")
    q_other = add_question(world, "Elsewhere?", document=other_document, sources=())
    kept = student.save([(q_other, 2)], document=other_document).json()["attempt"]["id"]
    oldest = student.save([(q1, 2)]).json()["attempt"]["id"]
    for _ in range(49):
        assert student.save([(q1, 2)]).json()["removed_oldest"] is False

    # The screen warns before the removal, from the count of this one document.
    def counted(document: uuid.UUID, **extra: Any) -> dict[str, Any]:
        reply = student.client.get(
            f"{student.base}/practice-history",
            params={"document_id": str(document), "limit": 1, **extra},
            headers=student.headers,
        )
        assert reply.status_code == 200, reply.text
        return dict(reply.json())

    assert counted(world.document)["total"] == 50
    assert counted(other_document)["total"] == 1
    assert [i["id"] for i in counted(other_document)["items"]] == [kept]
    assert student.get("practice-history").json()["total"] == 51
    assert student.get("practice-history?document_id=nope").status_code == 422
    assert counted(uuid.uuid4())["total"] == 0

    with caplog.at_level(logging.INFO, logger="app"):
        assert student.save([(q1, 2)]).json()["removed_oldest"] is True

    assert any(f"target=attempt:{oldest}" in r.getMessage() for r in caplog.records)

    assert student.get(f"practice-history/{kept}").status_code == 200
    assert stored(world) == (51, 51)
