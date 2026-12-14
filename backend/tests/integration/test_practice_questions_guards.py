"""Guards of the practice questions that only show under concurrency or with a second document
(change `practice-question-bank`)."""

import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as StillWaiting

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.repositories.practice_repository import PracticeRepository
from tests.integration.test_practice_questions_api import (
    Material,
    Script,
    auth,
    client,
    first,
    generate,
    item,
    make_document,
    material,
    model,
)
from tests.sql_support import run, scalar

__all__ = ["client", "material", "model"]  # fixtures


def add_topic(url: str, document: uuid.UUID, subject: uuid.UUID, title: str) -> uuid.UUID:
    run(
        url,
        "INSERT INTO document_topic_sets (document_id, subject_id, source, revision) "
        "VALUES (:d, :s, 'teacher', 1)",
        d=document,
        s=subject,
    )
    found = scalar(
        url,
        "INSERT INTO document_topics (document_id, position, title, start_page, end_page) "
        "VALUES (:d, 0, :t, 1, 5) RETURNING id",
        d=document,
        t=title,
    )
    return uuid.UUID(str(found))


def test_a_topic_of_another_document_is_unknown(
    client: TestClient, material: Material, model: Script
) -> None:
    other = make_document(material.url, material.subject, (1,))
    foreign = add_topic(material.url, other, material.subject, "Foreign topic")

    response = generate(client, material, topic_id=str(foreign))
    listed = client.get(material.path, headers=auth(client, material.owner))

    assert response.status_code == 404
    assert model.calls == []
    assert listed.json()["topics"] == []


def test_a_writer_waits_for_the_other_and_respects_the_limit(
    client: TestClient, material: Material, model: Script
) -> None:
    headers = auth(client, material.owner)
    engine = create_engine(material.url)
    try:
        with engine.connect() as holder, ThreadPoolExecutor(1) as pool:
            holder.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
                {"k": f"practice:{material.document}"},
            )
            holder.execute(
                text(
                    "INSERT INTO practice_questions (document_id, subject_id, state, text, "
                    "options, correct_option, explanation, revision) SELECT :d, :s, 'draft', 'q', "
                    "ARRAY['a','b','c','d'], 0, 'e', 1 FROM generate_series(1, 100)"
                ),
                {"d": material.document, "s": material.subject},
            )
            call = pool.submit(client.post, material.path, json={"count": 2}, headers=headers)
            with pytest.raises(StillWaiting):
                call.result(timeout=1.5)
            holder.commit()
            response = call.result(timeout=30)
    finally:
        engine.dispose()

    assert response.status_code == 409, response.text
    assert response.json()["details"] == {"reason": "limit_reached"}
    assert scalar(material.url, "SELECT count(*) FROM practice_questions") == 100


def test_a_write_that_loses_the_race_is_stale(
    client: TestClient, material: Material, model: Script
) -> None:
    question = first(client, material)
    headers = auth(client, material.owner)
    path = f"/api/v1/subjects/{material.subject}/practice-questions/{question['id']}/publish"
    engine = create_engine(material.url)
    try:
        with engine.connect() as holder, ThreadPoolExecutor(1) as pool:
            holder.execute(
                text("UPDATE practice_questions SET revision = 2 WHERE id = :i"),
                {"i": question["id"]},
            )
            call = pool.submit(client.post, path, json={"revision": 1}, headers=headers)
            with pytest.raises(StillWaiting):
                call.result(timeout=1.5)
            holder.commit()
            response = call.result(timeout=30)
    finally:
        engine.dispose()

    assert response.status_code == 409, response.text
    assert response.json()["details"] == {"reason": "stale"}
    assert (
        scalar(material.url, "SELECT state FROM practice_questions WHERE revision = 2") == "draft"
    )


def test_a_document_deleted_while_storing_is_not_found(
    client: TestClient, material: Material, model: Script, monkeypatch: pytest.MonkeyPatch
) -> None:
    add = PracticeRepository.add

    def delete_then_add(self: PracticeRepository, *args: object) -> uuid.UUID:
        run(material.url, "DELETE FROM documents WHERE id = :d", d=material.document)
        return add(self, *args)  # type: ignore[arg-type]

    monkeypatch.setattr(PracticeRepository, "add", delete_then_add)

    response = generate(client, material)

    assert response.status_code == 404, response.text
    assert scalar(material.url, "SELECT count(*) FROM practice_questions") == 0


def test_the_drafts_of_one_generation_keep_the_order_of_the_model(
    client: TestClient, material: Material, model: Script
) -> None:
    for first_number in (1, 3, 5):
        model.answer = json.dumps([item(first_number), item(first_number + 1)])
        generate(client, material)

    response = client.get(material.path, headers=auth(client, material.owner))

    texts = [q["text"] for q in response.json()["items"]]
    assert texts == [f"Question {number}?" for number in range(1, 7)]


def test_a_new_draft_is_not_updated_before_it_exists(
    client: TestClient, material: Material, model: Script
) -> None:
    question = first(client, material)

    assert question["updated_at"] >= question["created_at"]


def test_a_writer_that_waited_does_not_repeat_what_the_other_stored(
    client: TestClient, material: Material, model: Script
) -> None:
    """Change `practice-question-output-hardening`: the bank is compared after the lock."""
    headers = auth(client, material.owner)
    engine = create_engine(material.url)
    try:
        with engine.connect() as holder, ThreadPoolExecutor(1) as pool:
            holder.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
                {"k": f"practice:{material.document}"},
            )
            waiting = pool.submit(client.post, material.path, json={"count": 2}, headers=headers)
            with pytest.raises(StillWaiting):
                waiting.result(timeout=1)
            holder.execute(
                text(
                    "INSERT INTO practice_questions (subject_id, document_id, state, text, "
                    "options, correct_option, explanation, revision) VALUES (:s, :d, 'draft', "
                    "'Question 1?', ARRAY['a', 'b', 'c', 'd'], 0, 'e', 1)"
                ),
                {"s": material.subject, "d": material.document},
            )
            holder.commit()
            response = waiting.result(timeout=30)
    finally:
        engine.dispose()

    assert response.status_code == 201, response.text
    body = response.json()
    assert [q["text"] for q in body["items"]] == ["Question 2?"]
    assert body["duplicates"] == 1
