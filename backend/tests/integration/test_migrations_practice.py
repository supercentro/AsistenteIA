"""Migration 0017: practice questions and the purpose of a metered call.

Change `practice-question-bank`, task 1.1. Built from scratch on the guarded test database;
fictitious rows only. The downgrade drops the two tables and the column and nothing else.
"""

import uuid

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.database import Base
from tests.db_support import alembic_config, drop_everything, guarded_engine
from tests.sql_support import (
    count,
    insert_chunk,
    insert_document,
    insert_subject,
    insert_user,
    run,
    scalar,
)

TABLES = ("practice_questions", "practice_question_sources")

_QUESTION = (
    "INSERT INTO practice_questions (id, subject_id, document_id, state, text, options, "
    "correct_option, explanation, revision, topic_title, topic_start_page, topic_end_page) "
    "VALUES (:id, :subject, :document, :state, :text, CAST(:options AS text[]), :correct, "
    ":explanation, :revision, :title, :start, :end)"
)


def columns(url: str) -> set[tuple[str, str]]:
    with guarded_engine(url) as engine, engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT table_name, column_name FROM information_schema.columns "
                "WHERE table_schema = 'public'"
            )
        )
        return {(str(row[0]), str(row[1])) for row in rows}


def question(url: str, subject: uuid.UUID, document: uuid.UUID, **changes: object) -> uuid.UUID:
    values: dict[str, object] = {
        "id": uuid.uuid4(),
        "subject": subject,
        "document": document,
        "state": "draft",
        "text": "q",
        "options": ["a", "b", "c", "d"],
        "correct": 0,
        "explanation": "e",
        "revision": 1,
        "title": None,
        "start": None,
        "end": None,
    }
    values.update(changes)
    run(url, _QUESTION, **values)
    return uuid.UUID(str(values["id"]))


def material(url: str) -> tuple[uuid.UUID, uuid.UUID]:
    teacher = insert_user(url, "teacher-0017@example.com", "teacher")
    subject = insert_subject(url, teacher, "Fictitious")
    document = insert_document(url, subject)
    insert_chunk(url, document, subject)
    return subject, document


def test_the_round_trip_touches_only_its_own_objects(test_db_url: str) -> None:
    drop_everything(test_db_url)
    config = alembic_config(test_db_url)
    command.upgrade(config, "0016")
    before = columns(test_db_url)
    subject, document = material(test_db_url)
    run(
        test_db_url,
        "INSERT INTO llm_usage_events (id, occurred_at, model, backend, outcome, latency_ms) "
        "VALUES (gen_random_uuid(), now(), 'm', 'fake', 'success', 1)",
    )

    command.upgrade(config, "0017")

    added = columns(test_db_url) - before
    assert {table for table, _ in added} == {*TABLES, "llm_usage_events"}
    assert ("llm_usage_events", "purpose") in added
    assert scalar(test_db_url, "SELECT purpose FROM llm_usage_events") == "chat"
    question(test_db_url, subject, document)

    command.downgrade(config, "0016")

    assert columns(test_db_url) == before
    assert count(test_db_url, "llm_usage_events") == 1
    assert count(test_db_url, "documents") == 1 and count(test_db_url, "document_chunks") == 1

    command.upgrade(config, "0017")
    assert count(test_db_url, "practice_questions") == 0


def test_questions_and_sources_go_with_the_document(test_db_url: str) -> None:
    drop_everything(test_db_url)
    command.upgrade(alembic_config(test_db_url), "head")
    subject, document = material(test_db_url)
    stored = question(test_db_url, subject, document, title="t", start=1, end=2)
    run(
        test_db_url,
        "INSERT INTO practice_question_sources (question_id, chunk_id, page_number) "
        "SELECT :q, id, page_number FROM document_chunks",
        q=stored,
    )

    run(test_db_url, "DELETE FROM documents WHERE id = :d", d=document)

    assert count(test_db_url, "practice_questions") == 0
    assert count(test_db_url, "practice_question_sources") == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"state": "live"},
        {"text": "   "},
        {"text": "x" * 501},
        {"options": ["a", "b", "c"]},
        {"options": ["a", "b", "c", "d", "e"]},
        {"correct": 4},
        {"correct": -1},
        {"explanation": ""},
        {"explanation": "x" * 1001},
        {"revision": 0},
        {"title": "only a title"},
        {"title": "t", "start": 3, "end": 2},
    ],
)
def test_the_database_refuses_a_malformed_question(
    test_db_url: str, changes: dict[str, object]
) -> None:
    drop_everything(test_db_url)
    command.upgrade(alembic_config(test_db_url), "head")
    subject, document = material(test_db_url)

    with pytest.raises(IntegrityError):
        question(test_db_url, subject, document, **changes)


def test_a_question_cannot_name_another_subject(test_db_url: str) -> None:
    drop_everything(test_db_url)
    command.upgrade(alembic_config(test_db_url), "head")
    _, document = material(test_db_url)
    teacher = insert_user(test_db_url, "other-0017@example.com", "teacher")

    with pytest.raises(IntegrityError):
        question(test_db_url, insert_subject(test_db_url, teacher, "Other"), document)


def test_the_purpose_is_checked(test_db_url: str) -> None:
    drop_everything(test_db_url)
    command.upgrade(alembic_config(test_db_url), "head")

    with pytest.raises(IntegrityError):
        run(
            test_db_url,
            "INSERT INTO llm_usage_events (id, occurred_at, model, backend, outcome, "
            "latency_ms, purpose) "
            "VALUES (gen_random_uuid(), now(), 'm', 'fake', 'success', 1, 'other')",
        )


def test_the_models_match_the_migrations(test_db_url: str) -> None:
    drop_everything(test_db_url)
    command.upgrade(alembic_config(test_db_url), "head")
    with guarded_engine(test_db_url) as engine, engine.connect() as conn:
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []
