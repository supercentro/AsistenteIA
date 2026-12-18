"""`approve-student` and `revoke-student` against each other and against the deletion of the
account, on real connections (change `activity-student-eligibility`, finding F-4 of the independent
review). Each command ends with a result or a refusal, never an unhandled error. The racing tests
are smoke tests of the paths (the primary key alone guarantees one row per student); the claim about
the deletion of an account is proved by the deterministic two-session test. The table holds at most
one row per student. The audit rows are checked under the real roles in
`test_db_roles_student_eligibility.py`. Fictitious accounts only.
"""

import threading
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.core.database import create_db_engine, create_session_factory
from app.repositories.student_eligibility_repository import StudentEligibilityRepository
from app.services.student_eligibility_service import (
    EligibilityRefused,
    StudentEligibilityService,
    parse_batch,
)
from tests.sql_support import count, insert_user, run

ROUNDS = 15


@pytest.fixture
def factory(clean_db: str) -> Iterator[sessionmaker]:  # type: ignore[type-arg]
    engine: Engine = create_db_engine(clean_db)
    try:
        yield create_session_factory(engine)
    finally:
        engine.dispose()


def command(
    factory: sessionmaker,  # type: ignore[type-arg]
    action: str,
    emails: list[str],
) -> int | str:
    """What `app.cli` does for one command: its own session, all or nothing, commit at the end.
    Returns the number of changes, or `"refused"`."""
    with factory() as session:
        service = StudentEligibilityService(StudentEligibilityRepository(session))
        entries = parse_batch("\n".join(emails))
        try:
            result = service.approve(entries) if action == "approve" else service.revoke(entries)
        except EligibilityRefused:
            session.rollback()
            return "refused"
        session.commit()
        return result.changed


def together(*jobs: Callable[[], int | str]) -> list[int | str]:
    barrier = threading.Barrier(len(jobs))

    def start(job: Callable[[], int | str]) -> int | str:
        barrier.wait(timeout=30)
        return job()

    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        futures = [pool.submit(start, job) for job in jobs]
        return [future.result(timeout=60) for future in futures]  # raises an unhandled error


def accounts(url: str, n: int, tag: str) -> list[str]:
    emails = [f"{tag}-{index}@example.com" for index in range(n)]
    for email in emails:
        insert_user(url, email, "student")
    return emails


def test_many_approvals_of_the_same_students_change_each_student_once(
    clean_db: str,
    factory: sessionmaker,  # type: ignore[type-arg]
) -> None:
    emails = accounts(clean_db, 30, "same")

    results = together(*[lambda: command(factory, "approve", emails) for _ in range(8)])

    assert sum(r for r in results if isinstance(r, int)) == 30 and "refused" not in results
    assert count(clean_db, "student_metrics_eligibility") == 30


def test_an_approval_and_a_revocation_of_the_same_students_end_in_a_consistent_state(
    clean_db: str,
    factory: sessionmaker,  # type: ignore[type-arg]
) -> None:
    emails = accounts(clean_db, 12, "race")
    for _ in range(ROUNDS):
        together(
            lambda: command(factory, "approve", emails), lambda: command(factory, "revoke", emails)
        )
        rows = count(clean_db, "student_metrics_eligibility")
        distinct = count(
            clean_db, "(SELECT DISTINCT student_id FROM student_metrics_eligibility) d"
        )
        assert rows == distinct and rows <= 12


def test_an_approval_and_the_deletion_of_the_account_end_with_a_result_or_a_refusal(
    clean_db: str,
    factory: sessionmaker,  # type: ignore[type-arg]
) -> None:
    for round_ in range(ROUNDS):
        [email] = accounts(clean_db, 1, f"gone{round_}")

        def delete_account(email: str = email) -> int | str:
            run(clean_db, "DELETE FROM users WHERE email = :email", email=email)
            return 0

        outcomes = together(lambda e=email: command(factory, "approve", [e]), delete_account)  # type: ignore[misc]

        assert outcomes[0] in (0, 1, "refused")
        assert count(clean_db, "student_metrics_eligibility") == 0  # the cascade left nothing


def test_an_approval_waiting_for_the_deletion_of_the_account_ends_without_an_error(
    clean_db: str,
    factory: sessionmaker,  # type: ignore[type-arg]
) -> None:
    """Second review, N-1, deterministic: the deletion is not committed yet when the approval
    starts. The approval must wait for it and then find no account, not fail on the foreign key."""
    [email] = accounts(clean_db, 1, "pending-delete")
    engine = factory.kw["bind"]
    with engine.connect() as deleting:
        deleting.execute(text("DELETE FROM users WHERE email = :email"), {"email": email})
        with ThreadPoolExecutor(max_workers=1) as pool:
            approval = pool.submit(lambda: command(factory, "approve", [email]))
            time.sleep(1.0)  # the approval has read the account and now waits for the deletion
            deleting.commit()
            outcome = approval.result(timeout=60)  # an unhandled error would raise here

    assert outcome in (0, "refused")
    assert count(clean_db, "student_metrics_eligibility") == 0


def test_a_batch_with_a_refused_line_changes_nothing_even_when_another_command_runs(
    clean_db: str,
    factory: sessionmaker,  # type: ignore[type-arg]
) -> None:
    emails = accounts(clean_db, 5, "mixed")

    results = together(
        lambda: command(factory, "approve", [*emails, "nobody@example.com"]),
        lambda: command(factory, "approve", emails[:2]),
    )

    assert results[0] == "refused"
    assert count(clean_db, "student_metrics_eligibility") == 2  # only the second command's rows


def test_the_error_of_a_command_never_carries_an_email(
    clean_db: str,
    factory: sessionmaker,  # type: ignore[type-arg]
) -> None:
    with factory() as session, pytest.raises(EligibilityRefused) as caught:
        StudentEligibilityService(StudentEligibilityRepository(session)).approve(
            parse_batch("secret.person@example.com")
        )

    assert "secret.person" not in str(caught.value) and "@" not in str(caught.value)
