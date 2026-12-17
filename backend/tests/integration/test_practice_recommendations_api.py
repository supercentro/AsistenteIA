"""What to practise next, for a student's own saved practice (change
`adaptive-learning-recommendations`).

Fictitious data only and no real model. The five switches are off by default.
"""

import logging
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models.user import UserRole
from tests.integration.helpers import MakeUser, bearer, build_app, insert_enrollment, login_token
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
from tests.integration.test_student_learning_progress_api import Statements
from tests.integration.test_student_practice_api import (
    API,
    World,
    add_question,
    make_document,
    world,
)
from tests.sql_support import run, scalar

__all__ = ["world"]

SWITCHES = {**ON, "learning_progress_enabled": True, "adaptive_recommendations_enabled": True}


@pytest.fixture
def client(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db, **SWITCHES), raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def student(client: TestClient, world: World) -> Student:
    signed = Student(client, world, world.student)
    consent(client, signed.headers)
    return signed


def recommendations(student: Student) -> Any:
    return student.get("practice-recommendations")


def kinds(student: Student) -> list[tuple[str, str]]:
    body = recommendations(student).json()
    return [(item["kind"], item["title"] or item["filename"]) for item in body["items"]]


def document_with(world: World, name: str, questions: int) -> tuple[uuid.UUID, list[uuid.UUID]]:
    document = make_document(world.url, world.subject, name)
    return document, [
        add_question(world, f"{name} {n}?", document=document, sources=()) for n in range(questions)
    ]


# ---- switches, roles ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "off",
    [
        "adaptive_recommendations_enabled",
        "learning_progress_enabled",
        "practice_history_enabled",
        "student_practice_enabled",
        "practice_questions_enabled",
    ],
)
def test_every_one_of_the_five_switches_is_needed(clean_db: str, world: World, off: str) -> None:
    three(world)
    with TestClient(
        build_app(clean_db, **{**SWITCHES, off: False}), raise_server_exceptions=False
    ) as client:
        signed = Student(client, world, world.student)
        consent(client, signed.headers)

        assert recommendations(signed).status_code == 404


def test_turning_the_fifth_switch_off_leaves_the_progress_views(
    clean_db: str, world: World
) -> None:
    q1 = three(world)[0]
    with TestClient(
        build_app(clean_db, **{**SWITCHES, "adaptive_recommendations_enabled": False}),
        raise_server_exceptions=False,
    ) as client:
        signed = Student(client, world, world.student)
        consent(client, signed.headers)
        assert signed.save([(q1, 2)]).status_code == 201

        assert recommendations(signed).status_code == 404
        assert signed.get(f"practice-evolution/{world.document}").status_code == 200
        assert signed.get("practice-progress").status_code == 200
        assert signed.get("practice-history").status_code == 200


def test_everything_is_off_by_default(clean_db: str, world: World) -> None:
    with TestClient(build_app(clean_db), raise_server_exceptions=False) as client:
        assert recommendations(Student(client, world, world.student)).status_code == 404


@pytest.mark.parametrize("on", [False, True])
def test_other_roles_are_refused(
    clean_db: str, world: World, make_user: MakeUser, on: bool
) -> None:
    admin = make_user("admin-ar@example.com", UserRole.ADMIN)
    path = f"{API}/subjects/{world.subject}/practice-recommendations"
    with TestClient(
        build_app(clean_db, **(SWITCHES if on else {})), raise_server_exceptions=False
    ) as c:
        assert c.get(path).status_code == 401
        for user in (world.teacher, admin):
            assert c.get(path, headers=bearer(login_token(c, user.email))).status_code == 403


# ---- the rules --------------------------------------------------------------------------------


def test_nothing_saved_is_an_empty_list_even_with_published_questions(
    student: Student, world: World
) -> None:
    three(world)
    document_with(world, "other.pdf", 2)

    assert recommendations(student).json() == {"attempts": 0, "total": 0, "items": []}


def test_a_topic_mostly_wrong_is_to_reinforce_with_its_figures(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 0), (q2, 0), (q3, 2)])

    body = recommendations(student).json()

    assert body["attempts"] == 1 and body["total"] == 1
    assert body["items"] == [
        {
            "kind": "reinforce",
            "document_id": str(world.document),
            "filename": "apunte.pdf",
            "title": "Keys",
            "answered": 3,
            "correct": 1,
            "published": None,
            "few": False,
        }
    ]


def test_a_single_wrong_answer_is_to_look_and_few(student: Student, world: World) -> None:
    q1 = three(world)[0]
    student.save([(q1, 0)])

    item = recommendations(student).json()["items"][0]

    assert (item["kind"], item["few"]) == ("look", True)


def test_a_corrected_question_stops_being_recommended(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 0), (q2, 0), (q3, 0)])
    student.save([(q1, 2), (q2, 2), (q3, 2)])

    assert recommendations(student).json()["items"] == []


def test_a_document_with_questions_left_is_to_continue(student: Student, world: World) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])

    item = recommendations(student).json()["items"][0]

    assert (item["kind"], item["answered"], item["published"], item["correct"]) == (
        "continue",
        1,
        3,
        None,
    )


def test_a_question_edited_after_it_was_answered_does_not_count_as_answered(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 2), (q2, 2), (q3, 2)])
    assert recommendations(student).json()["items"] == []

    run(world.url, "UPDATE practice_questions SET revision = 2 WHERE id = :q", q=q1)

    item = recommendations(student).json()["items"][0]
    assert (item["kind"], item["answered"], item["published"]) == ("continue", 2, 3)


def test_an_untouched_document_is_to_start(student: Student, world: World) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 2), (q2, 2), (q3, 2)])
    document_with(world, "nuevo.pdf", 4)

    assert kinds(student) == [("start", "nuevo.pdf")]
    assert recommendations(student).json()["items"][0]["published"] == 4


def test_unpublished_and_deleted_questions_are_not_recommended(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 2), (q2, 2), (q3, 2)])
    document = make_document(world.url, world.subject, "draft.pdf")
    add_question(world, "Draft?", state="draft", document=document, sources=())
    run(world.url, "DELETE FROM practice_questions WHERE id = :q", q=q3)

    assert kinds(student) == []


def test_wrong_answers_to_questions_since_withdrawn_are_not_recommended(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 0), (q2, 0), (q3, 0)])  # three wrong answers
    assert [k for k, _ in kinds(student)] == ["reinforce"]
    run(
        world.url,
        "UPDATE practice_questions SET state = 'draft' WHERE document_id = :d",
        d=world.document,
    )

    assert kinds(student) == []


def topic_questions(world: World, topic: str, count: int) -> list[uuid.UUID]:
    return [add_question(world, f"{topic} {n}?", topic=topic) for n in range(count)]


def withdraw(world: World, questions: list[uuid.UUID], how: str) -> None:
    statement = {
        "draft": "UPDATE practice_questions SET state = 'draft' WHERE id = :q",
        "deleted": "DELETE FROM practice_questions WHERE id = :q",
    }[how]
    for question in questions:
        run(world.url, statement, q=question)


@pytest.mark.parametrize("how", ["draft", "deleted"])
def test_a_withdrawn_topic_beside_a_published_one_is_not_recommended(
    student: Student, world: World, how: str
) -> None:
    keys = topic_questions(world, "Keys", 3)
    joins = topic_questions(world, "Joins", 3)
    student.save([(q, 0) for q in keys])
    assert ("reinforce", "Keys") in kinds(student)

    withdraw(world, keys, how)
    student.save([(q, 2) for q in joins])  # everything still published, answered right

    assert kinds(student) == []


def test_a_topic_withdrawn_in_part_counts_only_its_published_questions(
    student: Student, world: World
) -> None:
    q1, q2, q3, q4 = topic_questions(world, "Keys", 4)
    student.save([(q1, 0), (q2, 0), (q3, 0), (q4, 2)])

    withdraw(world, [q1, q2], "draft")

    item = recommendations(student).json()["items"][0]
    assert (item["kind"], item["answered"], item["correct"], item["few"]) == ("look", 2, 1, True)


def test_a_question_published_again_counts_again(student: Student, world: World) -> None:
    keys = topic_questions(world, "Keys", 3)
    student.save([(q, 0) for q in keys])
    withdraw(world, keys, "draft")
    assert ("reinforce", "Keys") not in kinds(student)

    for question in keys:
        run(
            world.url, "UPDATE practice_questions SET state = 'published' WHERE id = :q", q=question
        )

    assert ("reinforce", "Keys") in kinds(student)


def test_withdrawing_keeps_the_stored_answers_and_the_figures_of_the_history(
    student: Student, world: World
) -> None:
    keys = topic_questions(world, "Keys", 3)
    student.save([(q, 0) for q in keys])
    history = student.get("practice-history").json()
    cumulative = student.get("practice-progress").json()

    withdraw(world, keys, "deleted")
    recommendations(student)

    assert scalar(world.url, "SELECT count(*) FROM practice_attempt_answers") == 3
    assert student.get("practice-history").json() == history
    assert student.get("practice-progress").json() == cumulative


def test_the_order_is_by_kind_and_the_list_is_bounded_with_its_total(
    student: Student, world: World
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 0), (q2, 0), (q3, 2)])
    for n in range(6):
        document_with(world, f"doc{n}.pdf", 2 + n)

    body = recommendations(student).json()

    assert body["total"] == 7 and len(body["items"]) == 5
    assert body["items"][0]["kind"] == "reinforce"
    assert [i["kind"] for i in body["items"][1:]] == ["start"] * 4
    assert [i["published"] for i in body["items"][1:]] == [7, 6, 5, 4]
    assert recommendations(student).json() == body


# ---- ownership and isolation -------------------------------------------------------------------


def test_another_students_practice_never_appears(
    client: TestClient, student: Student, world: World, make_user: MakeUser
) -> None:
    q1, q2, q3 = three(world)
    other_student(client, world, make_user, "ar-other@example.com").save(
        [(q1, 0), (q2, 0), (q3, 0)]
    )

    assert recommendations(student).json() == {"attempts": 0, "total": 0, "items": []}


def test_another_students_answers_never_change_my_list(
    client: TestClient, student: Student, world: World, make_user: MakeUser
) -> None:
    q1, q2, q3 = three(world)
    student.save([(q1, 2)])  # mine: one question right, two left
    other_student(client, world, make_user, "ar-both@example.com").save([(q1, 0), (q2, 0), (q3, 0)])

    items = recommendations(student).json()["items"]

    assert [(i["kind"], i["answered"], i["published"]) for i in items] == [("continue", 1, 3)]


def test_another_subjects_practice_stays_in_its_subject(
    client: TestClient, student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 2)])
    other = second_subject_of(world)
    elsewhere = Student(client, other, world.student)
    wrong = add_question(other, "Second?", sources=())
    elsewhere.save([(wrong, 0)])

    mine = recommendations(student).json()
    theirs = elsewhere.get("practice-recommendations").json()

    assert [i["filename"] for i in mine["items"]] == ["apunte.pdf"]
    assert [i["filename"] for i in theirs["items"]] == ["segundo.pdf"]


def test_without_enrolment_nothing_is_read_and_it_returns_with_enrolment(
    student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 0)])
    run(world.url, "DELETE FROM enrollments WHERE student_id = :s", s=world.student.id)
    assert recommendations(student).status_code == 404

    insert_enrollment(world.url, str(world.subject), world.student.id)

    assert recommendations(student).status_code == 200


def test_a_withdrawn_consent_still_reads(
    client: TestClient, student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 0)])
    assert client.delete(f"{API}/users/me/consent", headers=student.headers).status_code == 200

    assert recommendations(student).status_code == 200


def test_unknown_foreign_and_malformed_subjects_are_one_404(
    client: TestClient, student: Student, world: World
) -> None:
    foreign = second_subject_of(world)
    run(
        world.url,
        "DELETE FROM enrollments WHERE student_id = :s AND subject_id = :sub",
        s=world.student.id,
        sub=foreign.subject,
    )
    bodies = []
    for subject in (uuid.uuid4(), foreign.subject, "not-a-uuid"):
        response = client.get(
            f"{API}/subjects/{subject}/practice-recommendations", headers=student.headers
        )
        assert response.status_code == 404, subject
        bodies.append(response.json())

    # An unknown and a foreign subject are indistinguishable; a malformed one gets the shared
    # path-check message with the same status and code (as in TD-110 item 9).
    assert bodies[0] == bodies[1]
    assert bodies[2]["code"] == bodies[0]["code"]


# ---- derived only ---------------------------------------------------------------------------


def test_reading_creates_changes_and_deletes_nothing(student: Student, world: World) -> None:
    q1 = three(world)[0]
    student.save([(q1, 0)])
    before = stored(world)

    for _ in range(3):
        assert recommendations(student).status_code == 200

    assert stored(world) == before


def test_deleting_the_history_empties_the_list(student: Student, world: World) -> None:
    q1 = three(world)[0]
    attempt = student.save([(q1, 0)]).json()["attempt"]["id"]
    assert recommendations(student).json()["items"] != []
    assert student.delete(f"practice-history/{attempt}").status_code == 204

    assert recommendations(student).json() == {"attempts": 0, "total": 0, "items": []}


def test_the_response_carries_only_counts_kinds_and_names(student: Student, world: World) -> None:
    q1 = three(world)[0]
    student.save([(q1, 0)])

    def keys(value: Any) -> set[str]:
        if isinstance(value, dict):
            return set(value) | {k for v in value.values() for k in keys(v)}
        if isinstance(value, list):
            return {k for v in value for k in keys(v)}
        return set()

    assert keys(recommendations(student).json()) == {
        "attempts",
        "total",
        "items",
        "kind",
        "document_id",
        "filename",
        "title",
        "answered",
        "correct",
        "published",
        "few",
    }


def test_no_log_line_holds_a_figure_a_title_or_a_question(
    student: Student, world: World, caplog: pytest.LogCaptureFixture
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 0)])
    with caplog.at_level(logging.DEBUG, logger="app"):
        recommendations(student)

    for record in caplog.records:
        if record.name.startswith("app."):
            for word in ("Keys", "apunte", "Question 0", str(q1), str(world.document), "answered"):
                assert word not in record.getMessage()


def test_the_number_of_statements_does_not_grow_with_documents_or_attempts(
    student: Student, world: World
) -> None:
    q1 = three(world)[0]
    student.save([(q1, 0)])
    with Statements() as one:
        assert recommendations(student).status_code == 200
    for n in range(6):
        document, questions = document_with(world, f"more{n}.pdf", 3)
        student.save([(questions[0], 0)], document=document)
    for _ in range(20):
        student.save([(q1, 0)])
    with Statements() as many:
        assert recommendations(student).status_code == 200

    assert many.count == one.count
