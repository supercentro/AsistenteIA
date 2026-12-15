"""A save that meets a withdrawal, an unenrolment or an account deletion, in both orders.

Real PostgreSQL and real locks (change `practice-assessment`). Fictitious data only.
"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.integration.helpers import bearer, login_token
from tests.integration.test_account_deletion_races import blocked_on
from tests.integration.test_practice_assessment_api import (
    Student,
    client,
    stored,
    student,
    three,
)
from tests.integration.test_preferences_lifecycle import (
    Held,
    _release_held_connections,
    while_held,
)
from tests.integration.test_student_practice_api import API, World, world

__all__ = ["_release_held_connections", "client", "student", "world"]

WITHDRAWN = (
    "UPDATE users SET consent_withdrawn_version = consent_version, consent_version = NULL "
    "WHERE id = :s"
)


@pytest.mark.parametrize(
    ("change", "waiting_in", "status"),
    [
        ("withdrawal", "FOR SHARE", 403),
        ("unenrolment", "pg_advisory_xact_lock", 404),
        ("account deletion", "FOR SHARE", 401),
    ],
)
def test_a_change_in_flight_stops_the_save(
    student: Student, world: World, change: str, waiting_in: str, status: int
) -> None:
    question = three(world)[0]
    held = Held(world.url)
    if change == "withdrawal":
        held.execute(WITHDRAWN, s=world.student.id)
    elif change == "unenrolment":
        held.lock_student_subject(world.student.id, str(world.subject))
        held.execute("DELETE FROM enrollments WHERE student_id = :s", s=world.student.id)
    else:
        held.execute("DELETE FROM users WHERE id = :s", s=world.student.id)

    (answer,) = while_held(world.url, held, [lambda: student.save([(question, 2)])], waiting_in)

    assert answer.status_code == status, answer.text
    assert stored(world) == (0, 0)


@pytest.mark.parametrize(
    ("change", "waiting_in", "left"),
    [
        ("withdrawal", "FOR NO KEY UPDATE", (1, 1)),
        ("unenrolment", "pg_advisory_xact_lock", (1, 1)),
        ("account deletion", "DELETE FROM users", (0, 0)),
    ],
)
def test_a_save_that_commits_first_is_followed_by_the_change(
    client: TestClient,
    student: Student,
    world: World,
    change: str,
    waiting_in: str,
    left: tuple[int, int],
) -> None:
    question = three(world)[0]
    teacher = bearer(login_token(client, world.teacher.email))
    changes: dict[str, Callable[[], Any]] = {
        "withdrawal": lambda: client.delete(f"{API}/users/me/consent", headers=student.headers),
        "unenrolment": lambda: client.delete(
            f"{API}/subjects/{world.subject}/enrollments/{world.student.id}", headers=teacher
        ),
        "account deletion": lambda: client.request(
            "DELETE",
            f"{API}/users/me",
            json={"password": world.student.password},
            headers=student.headers,
        ),
    }
    # A lock of the user row keeps the save waiting after it holds the lock of student and subject.
    held = Held(world.url)
    held.execute("SELECT id FROM users WHERE id = :s FOR NO KEY UPDATE", s=world.student.id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        save = pool.submit(lambda: student.save([(question, 2)]))
        try:
            blocked_on(world.url, "FOR SHARE")()
            after = pool.submit(changes[change])
            blocked_on(world.url, waiting_in)()
        finally:
            held.release()
        saved, changed = save.result(timeout=30), after.result(timeout=30)
    held.close()

    assert saved.status_code == 201, saved.text
    assert changed.status_code in {200, 204}, changed.text
    assert stored(world) == left
