"""Migration 0018: saved practice. Change `practice-assessment`; fictitious rows only."""

import uuid

import pytest
from alembic import command
from sqlalchemy.exc import IntegrityError

from tests.db_support import alembic_config, drop_everything
from tests.sql_support import count, insert_document, insert_subject, insert_user, run

_ATTEMPT = (
    "INSERT INTO practice_attempts (id, student_id, subject_id, document_id, attempt_key, "
    "policy_version) VALUES (:id, :student, :subject, :document, :key, 'v')"
)
_ANSWER = (
    "INSERT INTO practice_attempt_answers (attempt_id, position, question_id, question_revision, "
    "selected_option, is_correct, topic_title, topic_start_page, topic_end_page) "
    "VALUES (:attempt, :position, :question, :revision, :option, true, :title, :start, :end)"
)


def _world(url: str) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    teacher = insert_user(url, "teacher-0018@example.com", "teacher")
    student = insert_user(url, "student-0018@example.com", "student")
    subject = insert_subject(url, teacher, "Fictitious")
    return student, subject, insert_document(url, subject, "a.pdf", "ready")


def _attempt(url: str, ids: tuple[uuid.UUID, uuid.UUID, uuid.UUID], **changes: object) -> uuid.UUID:
    values: dict[str, object] = {
        "id": uuid.uuid4(),
        "student": ids[0],
        "subject": ids[1],
        "document": ids[2],
        "key": uuid.uuid4(),
    }
    values.update(changes)
    run(url, _ATTEMPT, **values)
    found = values["id"]
    assert isinstance(found, uuid.UUID)
    return found


def _answer(url: str, attempt: uuid.UUID, **changes: object) -> None:
    values: dict[str, object] = {
        "attempt": attempt,
        "position": 0,
        "question": uuid.uuid4(),
        "revision": 1,
        "option": 0,
        "title": None,
        "start": None,
        "end": None,
    }
    values.update(changes)
    run(url, _ANSWER, **values)


def test_upgrade_downgrade_and_cascades(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0018")
    ids = _world(test_db_url)
    attempt = _attempt(test_db_url, ids)
    # A question identifier with no question is accepted: it is a historical value.
    _answer(test_db_url, attempt)

    run(test_db_url, "DELETE FROM documents WHERE id = :d", d=ids[2])

    assert count(test_db_url, "practice_attempts") == 0
    assert count(test_db_url, "practice_attempt_answers") == 0
    command.downgrade(config, "0017")
    assert (
        count(test_db_url, "information_schema.tables", "table_name LIKE 'practice_attempt%'") == 0
    )
    assert count(test_db_url, "practice_questions") == 0  # earlier tables stay
    command.upgrade(config, "head")


@pytest.mark.parametrize(
    "changes",
    [
        {"position": 100},
        {"position": -1},
        {"revision": 0},
        {"option": 4},
        {"title": "Keys"},
        {"title": "Keys", "start": 5, "end": 2},
    ],
)
def test_answer_checks(clean_db: str, changes: dict[str, object]) -> None:
    attempt = _attempt(clean_db, _world(clean_db))

    with pytest.raises(IntegrityError):
        _answer(clean_db, attempt, **changes)


def test_uniqueness_and_subject_of_the_document(clean_db: str) -> None:
    ids = _world(clean_db)
    key, question = uuid.uuid4(), uuid.uuid4()
    attempt = _attempt(clean_db, ids, key=key)
    _answer(clean_db, attempt, question=question)

    with pytest.raises(IntegrityError):
        _attempt(clean_db, ids, key=key)
    with pytest.raises(IntegrityError):
        _answer(clean_db, attempt, position=1, question=question)
    other = insert_subject(
        clean_db, insert_user(clean_db, "t2-0018@example.com", "teacher"), "Other"
    )
    with pytest.raises(IntegrityError):
        _attempt(clean_db, ids, subject=other)
