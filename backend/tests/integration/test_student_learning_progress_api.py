"""Evolution, coverage and overview of a student's own saved practice (change
`student-learning-progress`).

Fictitious data only and no real model. The four switches are off by default.
"""

import logging
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app.models.user import UserRole
from tests.integration.helpers import (
    MakeUser,
    bearer,
    build_app,
    insert_enrollment,
    insert_subject,
    login_token,
)
from tests.integration.test_practice_assessment_api import (
    ON,
    Student,
    consent,
    other_student,
    stored,
    three,
)
from tests.integration.test_practice_assessment_api import (
    second_subject as second_subject_of,
)
from tests.integration.test_student_practice_api import (
    API,
    World,
    add_question,
    make_document,
    world,
)
from tests.sql_support import run

__all__ = ["world"]

SWITCHES = {**ON, "learning_progress_enabled": True}


@pytest.fixture
def client(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db, **SWITCHES), raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def student(client: TestClient, world: World) -> Student:
    signed = Student(client, world, world.student)
    consent(client, signed.headers)
    return signed


def evolution(student: Student, document: uuid.UUID | None = None) -> Any:
    return student.get(f"practice-evolution/{document or student.world.document}")


def overview(student: Student, query: str = "") -> Any:
    return student.client.get(f"{API}/users/me/practice-overview{query}", headers=student.headers)


# ---- switches, roles ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "off",
    [
        "learning_progress_enabled",
        "practice_history_enabled",
        "student_practice_enabled",
        "practice_questions_enabled",
    ],
)
def test_every_one_of_the_four_switches_is_needed(clean_db: str, world: World, off: str) -> None:
    three(world)
    switches = {**SWITCHES, off: False}
    with TestClient(build_app(clean_db, **switches), raise_server_exceptions=False) as client:
        signed = Student(client, world, world.student)
        consent(client, signed.headers)

        assert evolution(signed).status_code == 404
        assert overview(signed).status_code == 404


def test_everything_is_off_by_default(clean_db: str, world: World) -> None:
    with TestClient(build_app(clean_db), raise_server_exceptions=False) as client:
        signed = Student(client, world, world.student)

        assert evolution(signed).status_code == 404
        assert overview(signed).status_code == 404


@pytest.mark.parametrize("on", [False, True])
def test_other_roles_are_refused(
    clean_db: str, world: World, make_user: MakeUser, on: bool
) -> None:
    admin = make_user("admin-lp@example.com", UserRole.ADMIN)
    routes = [
        f"{API}/subjects/{world.subject}/practice-evolution/{world.document}",
        f"{API}/users/me/practice-overview",
    ]
    with TestClient(
        build_app(clean_db, **(SWITCHES if on else {})), raise_server_exceptions=False
    ) as c:
        for path in routes:
            assert c.get(path).status_code == 401, path
        for user in (world.teacher, admin):
            headers = bearer(login_token(c, user.email))
            for path in routes:
                assert c.get(path, headers=headers).status_code == 403, path


# ---- evolution -------------------------------------------------------------------------------


def test_the_series_has_session_and_cumulative_results_apart(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    first = student.save([(q1, 0), (q2, 2)]).json()["attempt"]["id"]  # 1 of 2 right
    second = student.save([(q1, 2), (q3, 2)]).json()["attempt"]["id"]  # 2 of 2; q1 now right

    body = evolution(student).json()

    assert [p["attempt_id"] for p in body["points"]] == [first, second]
    assert [(p["answered"], p["correct"], p["session_percent"]) for p in body["points"]] == [
        (2, 1, 50),
        (2, 2, 100),
    ]
    assert [
        (p["cumulative_answered"], p["cumulative_correct"], p["cumulative_percent"])
        for p in body["points"]
    ] == [(2, 1, 50), (3, 3, 100)]
    assert body["document_id"] == str(world.document)
    assert body["change_points"] is None


def test_the_last_point_is_the_cumulative_figure_of_the_history(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 0), (q2, 2)])
    student.save([(q1, 2), (q3, 0)])

    last = evolution(student).json()["points"][-1]
    subject = student.get("practice-progress").json()["subject"]

    assert (
        last["cumulative_answered"],
        last["cumulative_correct"],
        last["cumulative_percent"],
    ) == (
        subject["answered"],
        subject["correct"],
        subject["percent"],
    )


def test_a_change_is_stated_only_from_three_attempts(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 0)])  # 0 %
    student.save([(q1, 0), (q2, 2)])  # 1 of 2 = 50 %
    assert evolution(student).json()["change_points"] is None

    student.save([(q1, 2), (q3, 2)])  # q1, q2, q3 right = 100 %

    assert evolution(student).json()["change_points"] == 100


def test_a_fall_is_a_negative_number(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 2)])
    student.save([(q2, 0)])
    student.save([(q3, 0)])

    assert evolution(student).json()["change_points"] == 33 - 100


def test_no_attempts_is_an_empty_series_with_no_percentage(student: Student, world: World) -> None:
    three(world)

    body = evolution(student).json()

    assert body["points"] == []
    assert body["change_points"] is None
    assert body["coverage"] == {"answered": 0, "published": 3}


def test_only_the_attempts_of_that_document_are_in_the_series(
    student: Student, world: World
) -> None:
    q1 = three(world)[0]
    other_document = make_document(world.url, world.subject, "otro.pdf")
    other_question = add_question(world, "Other?", document=other_document)
    student.save([(q1, 2)])
    student.save([(other_question, 2)], document=other_document)

    assert len(evolution(student).json()["points"]) == 1
    assert len(evolution(student, other_document).json()["points"]) == 1


def test_another_student_never_enters_the_figures(
    client: TestClient, student: Student, world: World, make_user: MakeUser
) -> None:
    q1, q2, _ = three(world)
    student.save([(q1, 2)])
    other = other_student(client, world, make_user, "other-lp@example.com")
    other.save([(q2, 0)])
    other.save([(q1, 0)])

    mine = evolution(student).json()
    theirs = evolution(other).json()

    assert len(mine["points"]) == 1 and mine["points"][0]["cumulative_percent"] == 100
    assert len(theirs["points"]) == 2
    assert overview(student).json()["items"][0]["attempts"] == 1


def test_a_question_edited_or_deleted_afterwards_leaves_the_series_alone(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 2), (q2, 0)])
    student.save([(q3, 2)])
    before = evolution(student).json()["points"]

    run(world.url, "UPDATE practice_questions SET revision = 2 WHERE id = :q", q=q1)
    run(world.url, "UPDATE practice_questions SET state = 'draft' WHERE id = :q", q=q2)
    run(world.url, "DELETE FROM practice_questions WHERE id = :q", q=q3)

    assert evolution(student).json()["points"] == before


def test_the_series_is_all_of_them_at_the_limit(student: Student, world: World) -> None:
    q1 = three(world)[0]
    for _ in range(51):
        student.save([(q1, 2)])

    body = evolution(student).json()

    assert len(body["points"]) == 50


# ---- coverage ------------------------------------------------------------------------------


def test_coverage_counts_published_questions_answered_at_their_current_revision(
    student: Student, world: World
) -> None:
    q1, q2, _ = three(world)
    student.save([(q1, 2), (q2, 0)])

    assert evolution(student).json()["coverage"] == {"answered": 2, "published": 3}

    run(world.url, "UPDATE practice_questions SET revision = 2 WHERE id = :q", q=q1)

    assert evolution(student).json()["coverage"] == {"answered": 1, "published": 3}


def test_unpublished_and_deleted_questions_are_in_neither_number(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 2), (q2, 2), (q3, 2)])

    run(world.url, "UPDATE practice_questions SET state = 'draft' WHERE id = :q", q=q1)
    run(world.url, "DELETE FROM practice_questions WHERE id = :q", q=q2)

    assert evolution(student).json()["coverage"] == {"answered": 1, "published": 1}


def test_a_document_without_published_questions_covers_zero_of_zero(
    student: Student, world: World
) -> None:
    empty = make_document(world.url, world.subject, "vacio.pdf")
    add_question(world, "Draft?", "draft", document=empty)

    assert evolution(student, empty).json()["coverage"] == {"answered": 0, "published": 0}


def test_a_question_answered_twice_is_covered_once(student: Student, world: World) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    student.save([(q1, 0)])

    assert evolution(student).json()["coverage"]["answered"] == 1


def test_another_students_answers_do_not_cover_my_questions(
    client: TestClient, student: Student, world: World, make_user: MakeUser
) -> None:
    q1 = three(world)[0]
    other_student(client, world, make_user, "cover-lp@example.com").save([(q1, 2)])

    assert evolution(student).json()["coverage"]["answered"] == 0


# ---- visibility -----------------------------------------------------------------------------


def test_without_enrolment_nothing_is_read_and_it_returns_with_enrolment(
    student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    run(world.url, "DELETE FROM enrollments WHERE student_id = :s", s=world.student.id)

    assert evolution(student).status_code == 404
    assert overview(student).json() == {"items": [], "total": 0}

    insert_enrollment(world.url, str(world.subject), world.student.id)
    assert len(evolution(student).json()["points"]) == 1


def test_a_withdrawn_consent_still_reads(
    client: TestClient, student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    assert client.delete(f"{API}/users/me/consent", headers=student.headers).status_code == 200

    assert evolution(student).status_code == 200
    assert overview(student).status_code == 200


def test_unknown_foreign_and_malformed_identifiers_are_one_404(
    student: Student, world: World
) -> None:
    three(world)
    second = second_subject_of(world)
    bodies = []
    for path in (
        f"practice-evolution/{uuid.uuid4()}",
        f"practice-evolution/{second.document}",  # a document of another subject
        "practice-evolution/nope",
    ):
        response = student.get(path)
        assert response.status_code == 404, path
        bodies.append(response.json())
    # An unknown document and one of another subject cannot be told apart; a malformed one is
    # refused by the shared path check with the same status and code.
    assert bodies[0] == bodies[1]
    assert bodies[0]["code"] == bodies[2]["code"] == "NOT_FOUND"
    foreign_subject = student.client.get(
        f"{API}/subjects/{uuid.uuid4()}/practice-evolution/{world.document}",
        headers=student.headers,
    )
    assert foreign_subject.status_code == 404


# ---- overview -------------------------------------------------------------------------------


def test_the_overview_lists_only_subjects_with_practice_most_recent_first(
    student: Student, world: World
) -> None:
    q1 = three(world)[0]
    practised = second_subject_of(world)
    never = uuid.UUID(insert_subject(world.url, world.teacher.id, "Never practised"))
    insert_enrollment(world.url, str(never), world.student.id)
    student.save([(q1, 2)])
    question = add_question(practised, "Later?", sources=())
    student.client.post(
        f"{API}/subjects/{practised.subject}/practice/{practised.document}/attempts",
        json={
            "attempt_key": str(uuid.uuid4()),
            "answers": [{"question_id": str(question), "revision": 1, "selected_option": 0}],
        },
        headers=student.headers,
    )

    body = overview(student).json()

    assert body["total"] == 2
    assert [item["subject_id"] for item in body["items"]] == [
        str(practised.subject),
        str(world.subject),
    ]
    first = body["items"][1]
    assert (first["attempts"], first["answered"], first["correct"], first["percent"]) == (
        1,
        1,
        1,
        100,
    )
    assert body["items"][0]["percent"] == 0
    assert str(never) not in {item["subject_id"] for item in body["items"]}


def test_the_overview_agrees_with_the_cumulative_figures(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 0), (q2, 2)])
    student.save([(q1, 2), (q3, 0)])

    item = overview(student).json()["items"][0]
    subject = student.get("practice-progress").json()["subject"]

    assert (item["answered"], item["correct"], item["percent"]) == (
        subject["answered"],
        subject["correct"],
        subject["percent"],
    )


def test_a_subject_left_is_not_listed(student: Student, world: World) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    run(world.url, "DELETE FROM enrollments WHERE student_id = :s", s=world.student.id)

    assert overview(student).json() == {"items": [], "total": 0}


def test_nothing_saved_is_an_empty_overview(student: Student, world: World) -> None:
    three(world)

    assert overview(student).json() == {"items": [], "total": 0}


def test_the_overview_is_paginated_and_bounded(student: Student, world: World) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])

    assert overview(student, "?limit=1&offset=1").json()["items"] == []
    assert overview(student, "?limit=1&offset=1").json()["total"] == 1
    for bad in ("?limit=0", "?limit=101", "?offset=-1", "?limit=x", "?offset=1000001"):
        assert overview(student, bad).status_code == 422, bad


def test_another_students_subjects_are_never_listed(
    client: TestClient, student: Student, world: World, make_user: MakeUser
) -> None:
    q1 = three(world)[0]
    other_student(client, world, make_user, "ov-lp@example.com").save([(q1, 2)])

    assert overview(student).json() == {"items": [], "total": 0}


# ---- derived only ---------------------------------------------------------------------------


def test_reading_creates_changes_and_deletes_nothing(student: Student, world: World) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    before = stored(world)

    for _ in range(3):
        assert evolution(student).status_code == 200
        assert overview(student).status_code == 200

    assert stored(world) == before


def test_deleting_removes_what_is_read(client: TestClient, student: Student, world: World) -> None:
    q1 = three(world)[0]
    attempt = student.save([(q1, 2)]).json()["attempt"]["id"]
    assert student.delete(f"practice-history/{attempt}").status_code == 204

    assert evolution(student).json()["points"] == []
    assert overview(student).json() == {"items": [], "total": 0}
    assert (
        client.delete(f"{API}/users/me/practice-history", headers=student.headers).status_code
        == 204
    )


def test_the_document_or_the_account_removes_the_series(
    client: TestClient, student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])

    run(world.url, "DELETE FROM documents WHERE id = :d", d=world.document)

    assert evolution(student).status_code == 404
    assert overview(student).json() == {"items": [], "total": 0}


def test_the_responses_carry_no_level_rank_or_recommendation(
    student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])

    def keys(value: Any) -> set[str]:
        if isinstance(value, dict):
            return set(value) | {k for v in value.values() for k in keys(v)}
        if isinstance(value, list):
            return {k for v in value for k in keys(v)}
        return set()

    found = keys(evolution(student).json()) | keys(overview(student).json())

    assert found == {
        "document_id",
        "filename",
        "points",
        "attempt_id",
        "created_at",
        "answered",
        "correct",
        "session_percent",
        "cumulative_answered",
        "cumulative_correct",
        "cumulative_percent",
        "change_points",
        "coverage",
        "published",
        "items",
        "total",
        "subject_id",
        "subject_name",
        "attempts",
        "last_practised_at",
        "percent",
    }


def test_no_log_line_holds_a_figure_or_a_question(
    student: Student, world: World, caplog: pytest.LogCaptureFixture
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    with caplog.at_level(logging.DEBUG, logger="app"):
        evolution(student)
        overview(student)

    messages = [r.getMessage() for r in caplog.records if r.name.startswith("app.")]
    for message in messages:
        for word in ("percent", "correct", "Question 0", str(q1), "answered"):
            assert word not in message


# ---- bounded work -----------------------------------------------------------------------------


class Statements:
    """Counts the statements the database receives while a block runs."""

    def __init__(self) -> None:
        self.count = 0

    def __enter__(self) -> "Statements":
        event.listen(Engine, "before_cursor_execute", self._count)
        return self

    def __exit__(self, *_: object) -> None:
        event.remove(Engine, "before_cursor_execute", self._count)

    def _count(self, *_: object) -> None:
        self.count += 1


def test_the_number_of_statements_does_not_grow_with_the_attempts(
    student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    with Statements() as one:
        assert evolution(student).status_code == 200
        assert overview(student).status_code == 200
    for _ in range(49):
        student.save([(q1, 2)])
    with Statements() as many:
        assert evolution(student).status_code == 200
        assert overview(student).status_code == 200

    assert many.count == one.count
