"""The teacher aggregates count eligible students only (change `activity-student-eligibility`,
tasks 2.5 and 2.6), through the real routes and SQL. Fictitious data; the switches are on for
these tests only.

The sizes are the ones of `activity-privacy-hardening`: a figure needs at least five students.
"""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.database import create_db_engine, create_session_factory
from app.models.user import UserRole
from app.repositories.activity_repository import ActivityRepository
from app.repositories.signal_repository import SignalRepository
from tests.activity_support import Classroom, at
from tests.integration.helpers import MakeUser, TestUser, bearer, build_app, login_token
from tests.integration.test_topic_ranking_endpoint import Course
from tests.sql_support import approve_student, count, run, scalar

API = "/api/v1"
WINDOW = {"start": "2026-03-02", "end": "2026-03-29"}
ON = {"teacher_activity_enabled": True, "teacher_topics_enabled": True}


@pytest.fixture
def enabled(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db, **ON), raise_server_exceptions=False) as client:
        yield client


@pytest.fixture
def owner(make_user: MakeUser) -> TestUser:
    return make_user("owner-elig@example.com", UserRole.TEACHER)


def read(client: TestClient, user: TestUser, subject: uuid.UUID, path: str = "") -> dict:  # type: ignore[type-arg]
    token = login_token(client, user.email, user.password)
    response = client.get(
        f"{API}/subjects/{subject}/activity{path}", params=WINDOW, headers=bearer(token)
    )
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


def week_cell(body: dict) -> int | None:  # type: ignore[type-arg]
    return body["questions"][0]["count"]  # type: ignore[no-any-return]


def test_a_class_padded_with_controlled_accounts_shows_nothing(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    """F8: four controlled accounts (3 questions each) and one real eligible student (2)."""
    room = Classroom(clean_db, students=5, teacher=uuid.UUID(owner.id), eligible=0)
    approve_student(clean_db, room.students[4])
    for student in room.students[:4]:
        for _ in range(3):
            room.turn(student, at("2026-03-03"))
    for _ in range(2):
        room.turn(room.students[4], at("2026-03-04"))

    body = read(enabled, owner, room.subject)

    assert body["enrolled_students"] == 5  # every enrolled account, approved or not (design D5)
    assert body["active_students"] is None
    assert body["suppressed"] is True
    assert all(period["count"] is None for period in body["questions"])
    assert body["no_material_rate"] is None


def test_five_eligible_students_show_the_figures_and_count_only_them(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    room = Classroom(clean_db, students=7, teacher=uuid.UUID(owner.id), eligible=5)
    for student in room.students:  # five eligible, two enrolled and not eligible
        room.turn(student, at("2026-03-03"))
        room.turn(student, at("2026-03-04"))

    body = read(enabled, owner, room.subject)

    assert body["enrolled_students"] == 7
    assert body["active_students"] == 5
    assert week_cell(body) == 10  # not 14


def test_the_enrolled_count_counts_students_who_are_not_eligible_too(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    room = Classroom(clean_db, students=8, teacher=uuid.UUID(owner.id), eligible=6)

    body = read(enabled, owner, room.subject)

    assert body["enrolled_students"] == 8


def test_the_approvals_change_nothing_a_teacher_can_see_below_the_minimum_group(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    """Finding F-1 of the review: with fewer than five eligible active students the whole response
    is the same whatever is approved, the enrolled count included, so the teacher cannot tell
    which of the accounts it enrolled are eligible nor when an approval happened."""
    room = Classroom(clean_db, students=6, teacher=uuid.UUID(owner.id), eligible=0)
    for student in room.students:
        room.turn(student, at("2026-03-03"))
    baseline = read(enabled, owner, room.subject)

    assert baseline["enrolled_students"] == 6
    for student in room.students[:4]:
        approve_student(clean_db, student)
        assert read(enabled, owner, room.subject) == baseline
    run(
        clean_db,
        "DELETE FROM student_metrics_eligibility WHERE student_id = :s",
        s=room.students[0],
    )
    assert read(enabled, owner, room.subject) == baseline


def test_the_enrolled_count_is_the_same_when_no_whole_week_may_be_shown(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    room = Classroom(clean_db, students=4, teacher=uuid.UUID(owner.id), eligible=0)
    token = login_token(enabled, owner.email, owner.password)
    removed = enabled.delete(
        f"{API}/subjects/{room.subject}/enrollments/{room.students[3]}", headers=bearer(token)
    )
    assert removed.status_code == 204  # the removal is today: no whole week remains
    before = read(enabled, owner, room.subject)
    approve_student(clean_db, room.students[0])
    approve_student(clean_db, room.students[1])

    after = read(enabled, owner, room.subject)

    assert before["window"]["weeks"] == 0 and after == before
    assert after["enrolled_students"] == 3


def test_a_student_who_is_not_eligible_changes_no_decision_to_show(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    """Four eligible students and many non-eligible ones: still withheld."""
    room = Classroom(clean_db, students=12, teacher=uuid.UUID(owner.id), eligible=4)
    for student in room.students:
        room.turn(student, at("2026-03-03"))

    body = read(enabled, owner, room.subject)

    assert body["active_students"] is None and week_cell(body) is None


def test_messages_before_the_approval_do_not_count(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    room = Classroom(clean_db, students=5, teacher=uuid.UUID(owner.id), eligible=0)
    for student in room.students:
        room.turn(student, at("2026-03-03"))  # before the approval
        approve_student(clean_db, student, since="2026-03-04T00:00:00+00:00")
        room.turn(student, at("2026-03-05"))  # after it

    body = read(enabled, owner, room.subject)

    assert body["active_students"] == 5
    assert week_cell(body) == 5  # one question each, the later one


def test_approving_a_student_does_not_change_a_week_that_has_ended(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    room = Classroom(clean_db, students=6, teacher=uuid.UUID(owner.id), eligible=5)
    for student in room.students:
        room.turn(student, at("2026-03-03"))
        room.turn(student, at("2026-03-04"))
    before = read(enabled, owner, room.subject)

    # The operator approves the sixth student now: the ended week keeps its figures.
    approve_student(clean_db, room.students[5], since=datetime.now(UTC).isoformat())
    after = read(enabled, owner, room.subject)

    assert after["questions"] == before["questions"]
    assert week_cell(before) == 10


def test_a_revocation_removes_the_student_from_every_week_and_a_new_approval_restarts(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    room = Classroom(clean_db, students=6, teacher=uuid.UUID(owner.id), eligible=6)
    for student in room.students:
        room.turn(student, at("2026-03-03"))
    assert week_cell(read(enabled, owner, room.subject)) == 6

    run(
        clean_db,
        "DELETE FROM student_metrics_eligibility WHERE student_id = :s",
        s=room.students[0],
    )
    revoked = read(enabled, owner, room.subject)
    assert revoked["enrolled_students"] == 6 and week_cell(revoked) == 5

    approve_student(clean_db, room.students[0], since=datetime.now(UTC).isoformat())
    again = read(enabled, owner, room.subject)
    assert week_cell(again) == 5  # the old message of that student does not return


def test_the_topic_ranking_ignores_students_who_are_not_eligible(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    course = Course(clean_db, students=8, teacher=uuid.UUID(owner.id), eligible=0)
    document, chunks = course.pdf("unit.pdf")
    token = login_token(enabled, owner.email, owner.password)
    defined = enabled.put(
        f"{API}/subjects/{course.subject}/documents/{document}/topics",
        json={"revision": 0, "topics": [{"title": "Modelo", "start_page": 1, "end_page": 3}]},
        headers=bearer(token),
    )
    assert defined.status_code == 200, defined.text
    when = datetime.now(UTC) - timedelta(days=14)
    for student in course.students[:5]:
        course.answer(student, when, chunks[1])

    ranking = enabled.get(f"{API}/subjects/{course.subject}/activity/topics", headers=bearer(token))
    assert ranking.status_code == 200, ranking.text
    assert all(
        topic["answers"] is None or topic["answers"] == 0 for topic in ranking.json()["topics"]
    )

    for student in course.students[:5]:
        approve_student(clean_db, student, since=(when - timedelta(days=1)).isoformat())
    shown = enabled.get(f"{API}/subjects/{course.subject}/activity/topics", headers=bearer(token))
    assert [t["answers"] for t in shown.json()["topics"]] == [5]


def test_the_signal_reads_ignore_students_who_are_not_eligible(clean_db: str) -> None:
    room = Classroom(clean_db, students=6, eligible=0)
    for student in room.students:
        room.turn(student, at("2026-03-03"))
    engine = create_db_engine(clean_db)
    try:
        with create_session_factory(engine)() as session:
            repository = SignalRepository(session)
            start, end = at("2026-03-02"), at("2026-03-29")

            def read() -> int:
                return len(
                    list(
                        repository.messages(
                            teacher_id=room.teacher, subject_id=room.subject, start=start, end=end
                        )
                    )
                )

            assert read() == 0
            for student in room.students:
                approve_student(clean_db, student)
            assert read() == 12
            assert (
                ActivityRepository(session).enrolled_count(
                    teacher_id=room.teacher, subject_id=room.subject
                )
                == 6
            )
    finally:
        engine.dispose()


def test_a_student_who_is_not_eligible_keeps_the_own_data(
    enabled: TestClient, clean_db: str, make_user: MakeUser
) -> None:
    student = make_user("plain-student@example.com", UserRole.STUDENT)
    token = login_token(enabled, student.email, student.password)

    for path in ("/users/me", "/conversations"):
        response = enabled.get(f"{API}{path}", headers=bearer(token))
        assert response.status_code == 200, (path, response.text)


def test_another_teacher_a_student_and_an_anonymous_caller_get_the_same_refusals(
    enabled: TestClient, clean_db: str, owner: TestUser, make_user: MakeUser
) -> None:
    room = Classroom(clean_db, students=5, teacher=uuid.UUID(owner.id))
    other = make_user("other-teacher-elig@example.com", UserRole.TEACHER)
    student = make_user("student-elig@example.com", UserRole.STUDENT)
    url = f"{API}/subjects/{room.subject}/activity"

    other_token = login_token(enabled, other.email, other.password)
    student_token = login_token(enabled, student.email, student.password)
    assert enabled.get(url, headers=bearer(other_token)).status_code == 404
    assert enabled.get(url, headers=bearer(student_token)).status_code == 403
    assert enabled.get(url).status_code == 401


# --- the eligibility is not exposed (task 2.6) ----------------------------------------------


def test_nothing_in_the_api_contract_mentions_the_eligibility(enabled: TestClient) -> None:
    from pathlib import Path

    schema = str(enabled.app.openapi()).lower()  # type: ignore[attr-defined]
    contract = (Path(__file__).resolve().parents[3] / "docs" / "api-spec.yml").read_text(
        encoding="utf-8"
    )

    for text in (schema, contract.lower()):
        assert "eligib" not in text and "approve" not in text


def test_no_registered_route_grants_or_revokes_it(enabled: TestClient) -> None:
    paths = [getattr(route, "path", "") for route in enabled.app.routes]  # type: ignore[attr-defined]

    assert not [path for path in paths if "eligib" in path or "approv" in path]


def test_no_response_carries_it(
    enabled: TestClient, clean_db: str, owner: TestUser, make_user: MakeUser
) -> None:
    room = Classroom(clean_db, students=5, teacher=uuid.UUID(owner.id))
    student = make_user("student-field@example.com", UserRole.STUDENT)
    approve_student(clean_db, uuid.UUID(student.id))
    owner_token = login_token(enabled, owner.email, owner.password)
    student_token = login_token(enabled, student.email, student.password)

    for path, token in (
        ("/users/me", student_token),
        ("/users/me", owner_token),
        (f"/subjects/{room.subject}/activity", owner_token),
        ("/subjects", owner_token),
        (f"/subjects/{room.subject}/enrollments", owner_token),
    ):
        response = enabled.get(f"{API}{path}", params=WINDOW, headers=bearer(token))
        assert "eligib" not in response.text.lower(), path
        assert "approved_at" not in response.text, path


def test_deleting_the_account_removes_the_row_and_the_next_aggregate_stops_counting_it(
    enabled: TestClient, clean_db: str, owner: TestUser
) -> None:
    room = Classroom(clean_db, students=5, teacher=uuid.UUID(owner.id))
    for student in room.students:
        room.turn(student, at("2026-03-03"))
    assert read(enabled, owner, room.subject)["active_students"] == 5

    run(clean_db, "DELETE FROM users WHERE id = :s", s=room.students[0])

    assert count(clean_db, "student_metrics_eligibility") == 4
    assert read(enabled, owner, room.subject)["active_students"] is None
    assert scalar(clean_db, "SELECT count(*) FROM student_metrics_eligibility") == 4
