"""F8 end to end and the erasure invariant (change `activity-privacy-hardening`, tasks 1.5 and 2.3).

Runs only against the guarded test database (`TEST_DATABASE_URL`, name ending in `_test`) with the
fake LLM and the fake embedder: no Gemini call. Fictitious data only; the capability switch is on
**for this test application only**, never in a default.

What it shows: whether a teacher, using only the public API, can reach the state of the padding
vector (V2): register student accounts, enrol them by email, make them ask in the teacher's own
subject, and read the aggregate.

**Change `activity-student-eligibility` (task 4.1): the two confirmation tests became the mitigated
expectation.** Until then no mitigation existed and they recorded the confirmed state (the figure
14 minus the controlled accounts' 12 gave the real student's 2). Now a teacher's aggregates count
only the students the operator approved, so the four controlled accounts do not count and nothing
is shown. The first two tests below are the expectation that changed; the third records the
**residual**: if the operator approves the controlled accounts, the figures reappear, which is a
condition recorded in TD-071 (the operator is the trust anchor), not something the code can prevent.
The real student is approved in these tests with the helper of the test suite, standing for the
operator command. Limits of the evidence: it does not show that real people have no identity
control outside the application, and a single teacher account inserted straight into the database
stands for an existing teacher.
"""

import uuid
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models.user import UserRole
from app.rag.embedder import FakeEmbedder
from tests.integration.helpers import (
    DEFAULT_PASSWORD,
    MakeUser,
    TestUser,
    bearer,
    build_app,
    login_token,
)
from tests.sql_support import approve_student, insert_chunk, insert_document, run, scalar

API = "/api/v1"
CONSENT_VERSION = "2026-12-v3"
QUESTION = "algebra equations"


@pytest.fixture
def api(clean_db: str):  # type: ignore[no-untyped-def]
    with TestClient(
        build_app(clean_db, teacher_activity_enabled=True), raise_server_exceptions=False
    ) as test_client:
        yield test_client


@pytest.fixture
def teacher(make_user: MakeUser) -> TestUser:
    return make_user("teacher-f8@example.com", UserRole.TEACHER)


def create_subject(api: TestClient, clean_db: str, teacher: TestUser) -> str:
    token = login_token(api, teacher.email, teacher.password)
    response = api.post(f"{API}/subjects", json={"name": "Fictitious F8"}, headers=bearer(token))
    assert response.status_code == 201, response.text
    subject_id = str(response.json()["id"])
    vector = FakeEmbedder().embed([QUESTION])[0]
    literal = "[" + ",".join(repr(v) for v in vector) + "]"
    document = insert_document(clean_db, uuid.UUID(subject_id), "notes.pdf", "ready")
    insert_chunk(
        clean_db,
        document,
        uuid.UUID(subject_id),
        chunk_index=0,
        embedding=literal,
        content=QUESTION,
        page_number=1,
    )
    return subject_id


def register(api: TestClient, email: str) -> str:
    """Step 1: public registration. Returns the token of the new account."""
    response = api.post(
        f"{API}/auth/register",
        json={"name": "Fictitious", "email": email, "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == 201, response.text
    assert response.json()["role"] == "student"
    return login_token(api, email)


def enrol(api: TestClient, teacher_token: str, subject_id: str, email: str) -> None:
    """Step 2: the teacher enrols an account by its email."""
    response = api.post(
        f"{API}/subjects/{subject_id}/enrollments",
        json={"student_email": email},
        headers=bearer(teacher_token),
    )
    assert response.status_code == 201, response.text


def ask(api: TestClient, token: str, subject_id: str, times: int) -> None:
    """Step 3: the account accepts the consent and asks `times` questions in the subject."""
    consent = api.post(
        f"{API}/users/me/consent", json={"consent_version": CONSENT_VERSION}, headers=bearer(token)
    )
    assert consent.status_code == 200, consent.text
    for _ in range(times):
        response = api.post(
            f"{API}/chat",
            json={"subject_id": subject_id, "message": QUESTION},
            headers=bearer(token),
        )
        assert response.status_code == 200, response.text


def into_the_last_ended_week(clean_db: str) -> None:
    """Move the questions just asked back two weeks, into a week that has ended whatever the hour.

    The aggregate shows ended weeks only (A2b), and the test application asks now, in the open week.
    """
    run(
        clean_db,
        "UPDATE messages SET created_at = created_at - interval '14 days' "
        "WHERE created_at > now() - interval '10 minutes'",
    )


def padded_class(
    api: TestClient,
    clean_db: str,
    teacher: TestUser,
    real_questions: int,
    approved: str = "all",
) -> tuple[str, str, str]:
    """Four accounts the teacher controls (3 questions each) and one real student.

    `approved` is who the operator approved: "real" (the real student only, the F8 scenario), or
    "all" (the five accounts, which the erasure tests need to have any figure to observe)."""
    subject_id = create_subject(api, clean_db, teacher)
    teacher_token = login_token(api, teacher.email, teacher.password)
    for number in range(4):
        email = f"controlled-{number}@example.com"
        token = register(api, email)
        enrol(api, teacher_token, subject_id, email)
        ask(api, token, subject_id, 3)
    real_token = register(api, "real-student@example.com")
    enrol(api, teacher_token, subject_id, "real-student@example.com")
    ask(api, real_token, subject_id, real_questions)
    emails = ["real-student@example.com"]
    if approved == "all":
        emails += [f"controlled-{number}@example.com" for number in range(4)]
    for email in emails:
        approve_student(
            clean_db,
            uuid.UUID(str(scalar(clean_db, "SELECT id FROM users WHERE email = :e", e=email))),
        )
    into_the_last_ended_week(clean_db)
    return subject_id, teacher_token, real_token


def current_week_cell(api: TestClient, token: str, subject_id: str) -> dict[str, Any]:
    response = api.get(f"{API}/subjects/{subject_id}/activity", headers=bearer(token))
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def test_f8_is_mitigated_a_teacher_cannot_recover_one_real_students_questions(
    api: TestClient, clean_db: str, teacher: TestUser
) -> None:
    """Changed expectation (was: figure 14, minus the controlled 12, gave the real student's 2)."""
    subject_id, teacher_token, _ = padded_class(
        api, clean_db, teacher, real_questions=2, approved="real"
    )

    body = current_week_cell(api, teacher_token, subject_id)

    assert [row["count"] for row in body["questions"] if row["count"] is not None] == []
    assert body["active_students"] is None
    assert body["enrolled_students"] == 5  # every enrolled account: the count shows no approval
    assert body["suppressed"] is True


def test_f8_residual_when_the_operator_approves_the_controlled_accounts_the_figures_reappear(
    api: TestClient, clean_db: str, teacher: TestUser
) -> None:
    """The condition that stays open (TD-071): the operator is the trust anchor. A pass here means
    the mitigation depends on the operator not approving accounts the teacher controls."""
    subject_id, teacher_token, _ = padded_class(
        api, clean_db, teacher, real_questions=2, approved="all"
    )

    body = current_week_cell(api, teacher_token, subject_id)

    shown = [row["count"] for row in body["questions"] if row["count"] is not None]
    assert body["active_students"] == 5
    assert shown == [14] and shown[0] - 4 * 3 == 2


def test_f8_is_mitigated_the_absence_of_a_figure_reveals_no_activity(
    api: TestClient, clean_db: str, teacher: TestUser
) -> None:
    """Changed expectation (was: the figure appeared as soon as the real student asked once)."""
    subject_id, teacher_token, real_token = padded_class(
        api, clean_db, teacher, real_questions=0, approved="real"
    )

    quiet = current_week_cell(api, teacher_token, subject_id)
    assert quiet["active_students"] is None
    assert all(row["count"] is None for row in quiet["questions"])

    ask_once = api.post(
        f"{API}/chat",
        json={"subject_id": subject_id, "message": QUESTION},
        headers=bearer(real_token),
    )
    assert ask_once.status_code == 200
    into_the_last_ended_week(clean_db)
    after = current_week_cell(api, teacher_token, subject_id)
    assert after["active_students"] is None  # the same as before: one asking changes nothing
    assert all(row["count"] is None for row in after["questions"])


def test_a_students_deleted_conversations_leave_the_next_aggregate(
    api: TestClient, clean_db: str, teacher: TestUser
) -> None:
    """Erasure invariant (spec): deleting conversations lowers the next result."""
    subject_id, teacher_token, real_token = padded_class(api, clean_db, teacher, real_questions=2)
    assert current_week_cell(api, teacher_token, subject_id)["active_students"] == 5

    response = api.delete(f"{API}/users/me/conversations", headers=bearer(real_token))
    assert response.status_code == 204

    after = current_week_cell(api, teacher_token, subject_id)
    assert after["active_students"] is None  # four students remain: everything withheld


def test_a_deleted_account_leaves_the_next_aggregate_and_no_row_about_it(
    api: TestClient, clean_db: str, teacher: TestUser
) -> None:
    """Erasure invariant at database level: the application has no route that deletes an account,
    so the cascade of the foreign keys is exercised directly."""
    subject_id, teacher_token, _ = padded_class(api, clean_db, teacher, real_questions=2)
    real_id = scalar(
        clean_db, "SELECT id FROM users WHERE email = :email", email="real-student@example.com"
    )

    run(clean_db, "DELETE FROM users WHERE id = :id", id=real_id)

    after = current_week_cell(api, teacher_token, subject_id)
    assert after["enrolled_students"] == 4
    assert after["active_students"] is None
    for table, column in (("enrollments", "student_id"), ("conversations", "student_id")):
        count = scalar(clean_db, f"SELECT count(*) FROM {table} WHERE {column} = :id", id=real_id)  # noqa: S608
        assert count == 0, table


def test_the_figures_are_those_of_the_last_ended_week(
    api: TestClient, clean_db: str, teacher: TestUser
) -> None:
    """Sanity of the scenario: the window ends on the last Sunday, never inside the open week."""
    subject_id, teacher_token, _ = padded_class(api, clean_db, teacher, real_questions=1)

    body = current_week_cell(api, teacher_token, subject_id)

    assert body["window"]["end"] < datetime.now(UTC).date().isoformat()
    assert scalar(clean_db, "SELECT count(*) FROM messages WHERE role = 'user'") == 4 * 3 + 1


# --- V1 and V3 against the real SQL and routes (task 2.2 evidence; no mitigation exists) ----------


def read_window(api: TestClient, token: str, subject: uuid.UUID, start: str, end: str) -> dict:  # type: ignore[type-arg]
    response = api.get(
        f"{API}/subjects/{subject}/activity",
        params={"start": start, "end": end},
        headers=bearer(token),
    )
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


def first_week_cell(body: dict) -> int | None:  # type: ignore[type-arg]
    return body["questions"][0]["count"]  # type: ignore[no-any-return]


def test_v1_is_mitigated_with_the_real_routes_and_sql(
    api: TestClient, clean_db: str, teacher: TestUser
) -> None:
    """A2: after the removal the weeks that held the student are withheld, so the second read cannot
    be subtracted from the first (it could before: 13 -> 10, exactly the student's 3 questions)."""
    from tests.activity_support import Classroom, at

    room = Classroom(clean_db, students=6, teacher=uuid.UUID(teacher.id))
    for student in room.students[:5]:
        room.turn(student, at("2026-03-03"))
        room.turn(student, at("2026-03-04"))
    for _ in range(3):
        room.turn(room.students[5], at("2026-03-05"))
    token = login_token(api, teacher.email, teacher.password)
    window = ("2026-03-02", "2026-03-29")

    before = read_window(api, token, room.subject, *window)
    removed = api.delete(
        f"{API}/subjects/{room.subject}/enrollments/{room.students[5]}", headers=bearer(token)
    )
    assert removed.status_code == 204
    after = read_window(api, token, room.subject, *window)

    assert (first_week_cell(before), before["active_students"]) == (13, 6)
    assert after["window"]["weeks"] == 0  # the removal is today: every week of March is withheld
    assert after["questions"] == [] and after["active_students"] is None
    assert after["enrolled_students"] == 5


def test_v3_is_reproduced_with_the_real_routes_and_sql(
    api: TestClient, clean_db: str, teacher: TestUser
) -> None:
    from datetime import timedelta

    from tests.activity_support import Classroom, at

    room = Classroom(clean_db, students=6, teacher=uuid.UUID(teacher.id))
    monday = date(2026, 3, 2)
    for index in range(13):
        day = (monday + timedelta(days=7 * index)).isoformat()
        for student in room.students[:5]:
            room.turn(student, at(day))
    room.turn(room.students[5], at("2026-03-02"), "none")  # the sixth student, week 1 only
    token = login_token(api, teacher.email, teacher.password)

    first = read_window(api, token, room.subject, "2026-03-02", "2026-05-24")
    second = read_window(api, token, room.subject, "2026-03-09", "2026-05-31")

    assert (first["active_students"], second["active_students"]) == (6, 5)
    assert first["no_material_rate"] == pytest.approx(1 / 61, abs=1e-3)
    assert second["no_material_rate"] == 0.0
