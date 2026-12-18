"""The eligibility condition of the teacher aggregates (change `activity-student-eligibility`, 2.1).

The three counting sites of a teacher's aggregates must reference the eligibility table, and the
reads that belong to a student must not. The statements are compiled and read, so a fourth site
that forgets the condition, or a student-owned read that gains it, is noticed without a database.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.models.conversation import Conversation, Message, MessageRole
from app.repositories.activity_repository import ActivityRepository
from app.repositories.message_repository import MessageRepository
from app.repositories.signal_repository import SignalRepository

TABLE = "student_metrics_eligibility"
TEACHER = uuid.uuid4()
SUBJECT = uuid.uuid4()
START = datetime(2026, 1, 5, tzinfo=UTC)
END = datetime(2026, 1, 12, tzinfo=UTC)


class _Result:
    def scalar_one(self) -> int:
        return 0

    def __iter__(self) -> Any:
        return iter(())


class _CapturingSession:
    """Keeps the statements it is asked to run; returns no rows."""

    def __init__(self) -> None:
        self.statements: list[Any] = []

    def execute(self, statement: Any, *args: Any, **kwargs: Any) -> _Result:
        self.statements.append(statement)
        return _Result()


def _sql(statement: Any) -> str:
    return str(statement.compile(dialect=postgresql.dialect()))  # type: ignore[no-untyped-call]


def test_the_activity_scope_requires_an_eligible_student() -> None:
    statement = ActivityRepository._scoped(
        select(Message.id).select_from(Message),
        TEACHER,
        SUBJECT,
        START,
        END,
        MessageRole.USER,
    )

    sql = _sql(statement)
    assert TABLE in sql
    assert "approved_at" in sql  # counting starts at the approval (design D6)


def test_the_signal_scope_requires_an_eligible_student() -> None:
    statement = SignalRepository._scoped(
        select(Message.id).select_from(Message), TEACHER, SUBJECT, START, END
    )

    sql = _sql(statement)
    assert TABLE in sql
    assert "approved_at" in sql


def test_the_enrolled_count_does_not_depend_on_the_eligibility() -> None:
    session = _CapturingSession()

    ActivityRepository(session).enrolled_count(teacher_id=TEACHER, subject_id=SUBJECT)  # type: ignore[arg-type]

    [statement] = session.statements
    assert TABLE not in _sql(statement)  # design D5: it would reveal the approvals


def test_the_questions_and_answers_go_through_the_same_scope() -> None:
    session = _CapturingSession()
    repository = ActivityRepository(session)  # type: ignore[arg-type]

    repository.questions(teacher_id=TEACHER, subject_id=SUBJECT, start=START, end=END)
    repository.answers(teacher_id=TEACHER, subject_id=SUBJECT, start=START, end=END)

    assert session.statements, "no statement was run"
    assert all(TABLE in _sql(statement) for statement in session.statements)


def test_the_student_owned_reads_do_not_use_the_eligibility() -> None:
    session = _CapturingSession()

    MessageRepository(session).citation_details(uuid.uuid4(), uuid.uuid4())  # type: ignore[arg-type]

    [statement] = session.statements
    assert TABLE not in _sql(statement)
    assert Conversation.__tablename__ in _sql(statement)
