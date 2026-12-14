"""Practice questions against a real PostgreSQL (change `practice-question-bank`, task 3.1).

Fictitious data only and no real model. The capability is off by default.
"""

import json
import logging
import random
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.errors import LLMBlockedError, LLMUnavailableError
from app.models.user import UserRole
from tests.integration.helpers import (
    MakeUser,
    TestUser,
    bearer,
    build_app,
    insert_enrollment,
    insert_subject,
    login_token,
)
from tests.sql_support import count, insert_chunk, insert_document, run, scalar

API = "/api/v1"
ON = {"practice_questions_enabled": True, "practice_generation_rate_limit": "1000/minute"}


def item(n: int = 1, **changes: object) -> dict[str, object]:
    base: dict[str, object] = {
        "question": f"Question {n}?",
        "options": ["right", "wrong one", "wrong two", "wrong three"],
        "correct": 0,
        "explanation": "Because the material says so.",
        "sources": [1],
    }
    base.update(changes)
    return base


class Script:
    """The model of the tests: answers with what was set and keeps what it was asked."""

    def __init__(self) -> None:
        self.answer: str | BaseException = json.dumps([item(1), item(2)])
        self.calls: list[tuple[str, list[dict[str, str]]]] = []
        self.during: Callable[[], None] | None = None
        self.report = None
        self.schemas: list[dict[str, Any] | None] = []

    async def generate(
        self,
        system_prompt: str,
        user_messages: list[dict[str, str]],
        *,
        response_schema: dict[str, Any] | None = None,
    ) -> str:
        self.calls.append((system_prompt, user_messages))
        self.schemas.append(response_schema)
        if self.during is not None:
            self.during()
        if isinstance(self.answer, BaseException):
            raise self.answer
        return self.answer


@pytest.fixture
def model(monkeypatch: pytest.MonkeyPatch) -> Script:
    script = Script()
    monkeypatch.setattr("app.api.v1.endpoints.practice.build_llm_service", lambda _: script)
    return script


class _Keep(random.Random):
    """No shuffle, so that the other tests can name the options by position."""

    def shuffle(self, x: Any) -> None:
        return None


class _Rotate(random.Random):
    """Not its own inverse, so that a wrong remap of the correct option shows."""

    def shuffle(self, x: Any) -> None:
        x.append(x.pop(0))


@pytest.fixture(autouse=True)
def stable_order(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.practice_service._shuffler", _Keep(), raising=False)


@pytest.fixture
def client(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db, **ON), raise_server_exceptions=False) as test_client:
        yield test_client


@dataclass
class Material:
    url: str
    owner: TestUser
    subject: uuid.UUID
    document: uuid.UUID

    @property
    def path(self) -> str:
        return f"{API}/subjects/{self.subject}/documents/{self.document}/practice-questions"

    def question(self, question_id: object) -> str:
        return f"{API}/subjects/{self.subject}/practice-questions/{question_id}"


def make_document(
    url: str, subject: uuid.UUID, pages: tuple[int | None, ...], status: str = "ready"
) -> uuid.UUID:
    document = insert_document(url, subject, "secret-filename.pdf", status)
    for index, page in enumerate(pages):
        insert_chunk(
            url, document, subject, chunk_index=index, page_number=page, content=f"page-{page}"
        )
    return document


@pytest.fixture
def material(clean_db: str, make_user: MakeUser) -> Material:
    owner = make_user("owner-practice@example.com", UserRole.TEACHER)
    subject = uuid.UUID(insert_subject(clean_db, owner.id, "Fictitious databases"))
    return Material(clean_db, owner, subject, make_document(clean_db, subject, (1, 2, 5)))


def auth(client: TestClient, user: TestUser) -> dict[str, str]:
    return bearer(login_token(client, user.email, user.password))


def generate(client: TestClient, material: Material, **body: object) -> Any:
    return client.post(material.path, json=body, headers=auth(client, material.owner))


def listed(client: TestClient, material: Material) -> list[dict[str, Any]]:
    response = client.get(material.path, headers=auth(client, material.owner))
    assert response.status_code == 200, response.text
    items: list[dict[str, Any]] = response.json()["items"]
    return items


def first(client: TestClient, material: Material) -> dict[str, Any]:
    response = generate(client, material)
    assert response.status_code == 201, response.text
    question: dict[str, Any] = response.json()["items"][0]
    return question


def edit_body(question: dict[str, Any], **changes: object) -> dict[str, object]:
    body: dict[str, object] = {
        "revision": question["revision"],
        "text": "Edited?",
        "options": ["w", "x", "y", "z"],
        "correct_option": 2,
        "explanation": "Edited.",
    }
    body.update(changes)
    return body


def writes(client: TestClient, path: str, headers: dict[str, str]) -> list[int]:
    body = {"revision": 1, "text": "t", "options": ["a", "b", "c", "d"], "correct_option": 0}
    return [
        client.put(path, json={**body, "explanation": "e"}, headers=headers).status_code,
        client.post(f"{path}/publish", json={"revision": 1}, headers=headers).status_code,
        client.post(f"{path}/unpublish", json={"revision": 1}, headers=headers).status_code,
        client.delete(f"{path}?revision=1", headers=headers).status_code,
    ]


# --- generation -------------------------------------------------------------------------------


def test_drafts_are_stored_with_their_sources(
    client: TestClient, material: Material, model: Script
) -> None:
    response = generate(client, material, count=2)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["discarded"] == 0
    assert [q["state"] for q in body["items"]] == ["draft", "draft"]
    assert body["items"][0]["sources"] == [{"page_number": 1, "snippet": "page-1"}]
    assert body["items"][0]["correct_option"] == 0 and body["items"][0]["revision"] == 1
    assert listed(client, material) == body["items"]
    system, messages = model.calls[0]
    assert "page-5" in system and "secret-filename" not in system + str(messages)
    assert messages == [{"role": "user", "content": "Write 2 questions."}]


def test_the_default_is_five(client: TestClient, material: Material, model: Script) -> None:
    generate(client, material)

    assert model.calls[0][1][0]["content"] == "Write 5 questions."


def test_a_topic_limits_the_fragments_to_its_pages(
    client: TestClient, material: Material, model: Script
) -> None:
    run(
        material.url,
        "INSERT INTO document_topic_sets (document_id, subject_id, source, revision) "
        "VALUES (:d, :s, 'teacher', 1)",
        d=material.document,
        s=material.subject,
    )
    topic = scalar(
        material.url,
        "INSERT INTO document_topics (document_id, position, title, start_page, end_page) "
        "VALUES (:d, 0, 'secret-title', 2, 4) RETURNING id",
        d=material.document,
    )

    response = generate(client, material, topic_id=str(topic))

    assert response.status_code == 201, response.text
    system = model.calls[0][0]
    assert "page-2" in system and "page-1" not in system and "page-5" not in system
    assert "secret-title" not in system
    assert {s["page_number"] for q in response.json()["items"] for s in q["sources"]} == {2}
    origin = {"title": "secret-title", "start_page": 2, "end_page": 4}
    assert [q["topic"] for q in response.json()["items"]] == [origin, origin]

    run(material.url, "DELETE FROM document_topics")

    assert [q["topic"] for q in listed(client, material)] == [origin, origin]


def test_nothing_identifying_reaches_the_model_and_it_cannot_publish(
    client: TestClient, material: Material, model: Script
) -> None:
    model.answer = json.dumps([item(1, state="published")])

    body = generate(client, material).json()

    assert [(q["state"], q["topic"]) for q in body["items"]] == [("draft", None)]
    sent = model.calls[0][0] + str(model.calls[0][1])
    for secret in (
        material.owner.email,
        material.owner.id,
        "Test User",
        "Fictitious databases",
        "secret-filename",
        str(material.subject),
        str(material.document),
    ):
        assert secret not in sent


def test_invalid_items_are_discarded_and_counted(
    client: TestClient, material: Material, model: Script
) -> None:
    model.answer = json.dumps([item(1), item(2, sources=[99]), item(3, options=["a"])])

    body = generate(client, material).json()

    assert len(body["items"]) == 1 and body["discarded"] == 2
    assert count(material.url, "practice_questions") == 1


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        ("not json", "LLM_INVALID_OUTPUT"),
        (json.dumps([item(1, sources=[])]), "LLM_INVALID_OUTPUT"),
        (LLMUnavailableError(), "LLM_UNAVAILABLE"),
        (LLMBlockedError(), "LLM_BLOCKED"),
    ],
)
def test_a_failed_generation_stores_nothing(
    client: TestClient,
    material: Material,
    model: Script,
    answer: str | BaseException,
    code: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    model.answer = answer
    caplog.set_level(logging.DEBUG)

    response = generate(client, material)

    assert response.status_code == 502, response.text
    assert response.json()["code"] == code
    assert count(material.url, "practice_questions") == 0
    assert "page-1" not in caplog.text


@pytest.mark.parametrize("body", [{"count": 0}, {"count": 11}, {"count": "3"}, {"extra": 1}])
def test_a_bad_request_makes_no_call(
    client: TestClient, material: Material, model: Script, body: dict[str, object]
) -> None:
    assert generate(client, material, **body).status_code == 422
    assert model.calls == []


@pytest.mark.parametrize(("status", "pages"), [("processing", (1,)), ("ready", ())])
def test_nothing_to_generate_from(
    client: TestClient,
    material: Material,
    model: Script,
    status: str,
    pages: tuple[int, ...],
) -> None:
    material.document = make_document(material.url, material.subject, pages, status)

    response = generate(client, material)

    assert response.status_code == 409, response.text
    assert response.json()["details"]["reason"] in ("not_ready", "no_material")
    assert model.calls == []


def test_a_document_keeps_at_most_one_hundred(
    client: TestClient, material: Material, model: Script
) -> None:
    run(
        material.url,
        "INSERT INTO practice_questions (subject_id, document_id, state, text, options, "
        "correct_option, explanation, revision) SELECT :s, :d, 'draft', 'q', "
        "ARRAY['a','b','c','d'], 0, 'e', 1 FROM generate_series(1, 98)",
        s=material.subject,
        d=material.document,
    )

    refused = generate(client, material, count=3)

    assert refused.status_code == 409
    assert refused.json()["details"]["reason"] == "limit_reached"
    assert model.calls == []
    assert generate(client, material, count=2).status_code == 201


def test_the_limit_is_checked_again_after_the_call(
    client: TestClient, material: Material, model: Script
) -> None:
    def fill() -> None:
        run(
            material.url,
            "INSERT INTO practice_questions (subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision) SELECT :s, :d, 'draft', 'q', "
            "ARRAY['a','b','c','d'], 0, 'e', 1 FROM generate_series(1, 99)",
            s=material.subject,
            d=material.document,
        )

    model.during = fill

    assert generate(client, material, count=2).status_code == 409
    assert count(material.url, "practice_questions") == 99


def test_a_document_deleted_during_the_call_stores_nothing(
    client: TestClient, material: Material, model: Script
) -> None:
    model.during = lambda: run(
        material.url, "DELETE FROM documents WHERE id = :d", d=material.document
    )

    assert generate(client, material).status_code == 404
    assert count(material.url, "practice_questions") == 0


def test_no_transaction_is_open_during_the_call(
    client: TestClient, material: Material, model: Script
) -> None:
    seen: list[object] = []
    model.during = lambda: seen.append(
        scalar(
            material.url,
            "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
            "AND state = 'idle in transaction'",
        )
    )

    generate(client, material)

    assert seen == [0]


def test_generation_is_rate_limited_per_teacher(
    clean_db: str, material: Material, model: Script
) -> None:
    app = build_app(
        clean_db, practice_questions_enabled=True, practice_generation_rate_limit="1/minute"
    )
    with TestClient(app, raise_server_exceptions=False) as limited:
        assert generate(limited, material).status_code == 201
        assert generate(limited, material).status_code == 429

    assert len(model.calls) == 1


# --- review -----------------------------------------------------------------------------------


def test_publish_edit_unpublish_and_delete(
    client: TestClient, material: Material, model: Script
) -> None:
    question = first(client, material)
    path = material.question(question["id"])
    headers = auth(client, material.owner)

    published = client.post(f"{path}/publish", json={"revision": 1}, headers=headers).json()
    assert (published["state"], published["revision"]) == ("published", 2)

    edited = client.put(path, json=edit_body(published), headers=headers).json()
    assert (edited["state"], edited["revision"], edited["text"]) == ("draft", 3, "Edited?")
    assert edited["sources"] == question["sources"]

    client.post(f"{path}/publish", json={"revision": 3}, headers=headers)
    back = client.post(f"{path}/unpublish", json={"revision": 4}, headers=headers).json()
    assert (back["state"], back["revision"]) == ("draft", 5)

    assert client.delete(f"{path}?revision=5", headers=headers).status_code == 204
    assert question["id"] not in [q["id"] for q in listed(client, material)]
    assert count(material.url, "practice_question_sources") == 1


def test_a_stale_revision_changes_nothing(
    client: TestClient, material: Material, model: Script
) -> None:
    question = first(client, material)
    path = material.question(question["id"])
    headers = auth(client, material.owner)
    client.post(f"{path}/publish", json={"revision": 1}, headers=headers)

    assert writes(client, path, headers) == [409, 409, 409, 409]
    assert listed(client, material)[0]["state"] == "published"


@pytest.mark.parametrize(
    "changes",
    [
        {"options": ["a", "b", "c"]},
        {"options": ["a", "b", "c", "a"]},
        {"correct_option": 4},
        {"text": " "},
        {"text": "a\x00b"},
        {"text": "\ud800"},
        {"explanation": "x" * 1001},
        {"revision": 10**30},
    ],
)
def test_an_invalid_edit_changes_nothing(
    client: TestClient, material: Material, model: Script, changes: dict[str, object]
) -> None:
    question = first(client, material)

    response = client.put(
        material.question(question["id"]),
        content=json.dumps(edit_body(question, **changes)),
        headers={**auth(client, material.owner), "Content-Type": "application/json"},
    )

    assert response.status_code == 422, response.text
    assert listed(client, material)[0] == question


def test_questions_go_with_their_document(
    client: TestClient, material: Material, model: Script
) -> None:
    generate(client, material)
    headers = auth(client, material.owner)

    deleted = client.delete(
        f"{API}/subjects/{material.subject}/documents/{material.document}", headers=headers
    )

    assert deleted.status_code == 204, deleted.text
    assert count(material.url, "practice_questions") == 0
    assert count(material.url, "practice_question_sources") == 0
    assert client.get(material.path, headers=headers).status_code == 404


# --- refusals ---------------------------------------------------------------------------------


def test_off_by_default(clean_db: str, material: Material, model: Script) -> None:
    with TestClient(build_app(clean_db), raise_server_exceptions=False) as off:
        headers = auth(off, material.owner)
        assert generate(off, material).status_code == 404
        assert off.get(material.path, headers=headers).status_code == 404
        assert writes(off, material.question(uuid.uuid4()), headers) == [404] * 4

    assert model.calls == []


@pytest.mark.parametrize("on", [True, False])
def test_students_and_anonymous_callers_are_refused(
    clean_db: str, material: Material, model: Script, make_user: MakeUser, on: bool
) -> None:
    student = make_user("student-practice@example.com", UserRole.STUDENT)
    insert_enrollment(clean_db, str(material.subject), student.id)
    with TestClient(build_app(clean_db, **(ON if on else {}))) as app_client:
        for headers, status in ((auth(app_client, student), 403), ({}, 401)):
            assert app_client.post(material.path, json={}, headers=headers).status_code == status
            assert app_client.get(material.path, headers=headers).status_code == status
            path = material.question(uuid.uuid4())
            assert writes(app_client, path, headers) == [status] * 4

    assert model.calls == []


def test_another_teacher_reaches_nothing(
    client: TestClient, material: Material, model: Script, make_user: MakeUser
) -> None:
    question = first(client, material)
    other = make_user("other-practice@example.com", UserRole.TEACHER)
    headers = auth(client, other)
    model.calls.clear()

    assert client.post(material.path, json={}, headers=headers).status_code == 404
    assert client.get(material.path, headers=headers).status_code == 404
    assert writes(client, material.question(question["id"]), headers) == [404] * 4
    assert model.calls == []
    assert listed(client, material)[0] == question


def test_identifiers_that_do_not_belong_together(
    client: TestClient, material: Material, model: Script
) -> None:
    question = first(client, material)
    second = uuid.UUID(insert_subject(material.url, material.owner.id, "Second"))
    headers = auth(client, material.owner)
    model.calls.clear()
    crossed = f"{API}/subjects/{second}/documents/{material.document}/practice-questions"

    assert client.post(crossed, json={}, headers=headers).status_code == 404
    assert client.get(crossed, headers=headers).status_code == 404
    path = f"{API}/subjects/{second}/practice-questions/{question['id']}"
    assert writes(client, path, headers) == [404] * 4
    assert generate(client, material, topic_id=str(uuid.uuid4())).status_code == 404
    assert generate(client, material, topic_id="nope").status_code == 404
    assert writes(client, material.question("nope"), headers) == [404] * 4
    assert model.calls == []


def test_logs_hold_no_text(
    client: TestClient, material: Material, model: Script, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    question = first(client, material)
    client.put(
        material.question(question["id"]),
        json=edit_body(question, text="private-edit-text?"),
        headers=auth(client, material.owner),
    )

    for text in ("Question 1?", "page-1", "private-edit-text", "Because the material"):
        assert text not in caplog.text


def test_the_call_is_metered_as_practice(clean_db: str, material: Material, model: Script) -> None:
    app = build_app(clean_db, llm_usage_metering_enabled=True, **ON)
    with TestClient(app) as metered_client:
        generate(metered_client, material)

    assert scalar(material.url, "SELECT purpose FROM llm_usage_events") == "practice"


def test_the_list_offers_the_topics_of_the_document(client: TestClient, material: Material) -> None:
    run(
        material.url,
        "INSERT INTO document_topic_sets (document_id, subject_id, source, revision) "
        "VALUES (:d, :s, 'teacher', 1)",
        d=material.document,
        s=material.subject,
    )
    for position, (title, start, end) in enumerate((("Second", 3, 5), ("First", 1, 2))):
        run(
            material.url,
            "INSERT INTO document_topics (document_id, position, title, start_page, end_page) "
            "VALUES (:d, :p, :t, :a, :b)",
            d=material.document,
            p=position,
            t=title,
            a=start,
            b=end,
        )

    response = client.get(material.path, headers=auth(client, material.owner))

    topics = response.json()["topics"]
    assert [(t["title"], t["start_page"], t["end_page"]) for t in topics] == [
        ("First", 1, 2),
        ("Second", 3, 5),
    ]
    assert generate(client, material, topic_id=topics[0]["id"]).status_code == 201


# --- change `practice-question-output-hardening` -----------------------------------------------


def test_the_structure_is_asked_for_and_names_nothing(
    client: TestClient, material: Material, model: Script
) -> None:
    generate(client, material, count=2)

    schema = model.schemas[0]
    assert schema is not None and schema["type"] == "array"
    sent = json.dumps(schema)
    assert "Fictitious" not in sent and "secret" not in sent and str(material.subject) not in sent


def test_a_shuffled_draft_keeps_the_correct_text_and_an_edit_keeps_the_order(
    client: TestClient, material: Material, model: Script, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.services.practice_service._shuffler", _Rotate(), raising=False)

    model.answer = json.dumps([item(1, correct=1)])

    question = first(client, material)

    assert question["options"] == ["wrong one", "wrong two", "wrong three", "right"]
    assert question["options"][question["correct_option"]] == "wrong one"
    edited = client.put(
        material.question(question["id"]),
        json=edit_body(question),
        headers=auth(client, material.owner),
    )
    assert edited.json()["options"] == ["w", "x", "y", "z"]
    assert edited.json()["correct_option"] == 2


def test_a_question_the_bank_holds_is_not_added_again(
    client: TestClient, material: Material, model: Script
) -> None:
    question = first(client, material)
    client.post(
        f"{material.question(question['id'])}/publish",
        json={"revision": question["revision"]},
        headers=auth(client, material.owner),
    )
    model.answer = json.dumps(
        [item(9, question="question 1"), item(2), item(3), item(3, question="¿Question 3?")]
    )

    response = generate(client, material, count=5)

    assert response.status_code == 201, response.text
    body = response.json()
    assert [q["text"] for q in body["items"]] == ["Question 3?"]
    assert (body["duplicates"], body["discarded"]) == (3, 0)
    assert len(listed(client, material)) == 3


def test_only_duplicates_is_a_success_with_no_question(
    client: TestClient, material: Material, model: Script
) -> None:
    generate(client, material, count=2)

    response = generate(client, material, count=2)

    assert response.status_code == 201, response.text
    assert response.json() == {"items": [], "discarded": 0, "duplicates": 2}
    assert len(listed(client, material)) == 2


def test_duplicates_do_not_use_up_the_requested_count(
    client: TestClient, material: Material, model: Script
) -> None:
    generate(client, material, count=2)
    model.answer = json.dumps([item(1), item(3), item(4), item(5)])

    body = generate(client, material, count=2).json()

    assert [q["text"] for q in body["items"]] == ["Question 3?", "Question 4?"]
    assert (body["duplicates"], body["discarded"]) == (1, 1)


def test_the_same_text_in_another_document_is_stored(
    client: TestClient, material: Material, model: Script
) -> None:
    generate(client, material, count=2)
    other = make_document(material.url, material.subject, (1,))
    second = Material(material.url, material.owner, material.subject, other)

    body = generate(client, second, count=2).json()

    assert (len(body["items"]), body["duplicates"]) == (2, 0)


def test_duplicates_do_not_count_against_the_limit_of_a_document(
    client: TestClient, material: Material, model: Script
) -> None:
    for number in range(99):
        run(
            material.url,
            "INSERT INTO practice_questions (subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision) VALUES (:s, :d, 'draft', :t, "
            "ARRAY['a', 'b', 'c', 'd'], 0, 'e', 1)",
            s=material.subject,
            d=material.document,
            t=f"Question {number}?",
        )
    model.answer = json.dumps([item(1), item(200)])

    # One place left and one question asked: the duplicate does not take it.
    body = generate(client, material, count=1).json()

    assert [q["text"] for q in body["items"]] == ["Question 200?"]
    assert body["duplicates"] == 1


def test_a_copied_instruction_refuses_the_whole_answer(
    client: TestClient,
    material: Material,
    model: Script,
    caplog: pytest.LogCaptureFixture,
) -> None:
    model.answer = (
        "Do not mention fragments or their numbers in the question, the options or the "
        "explanation.\n" + json.dumps([item(1)])
    )
    with caplog.at_level(logging.INFO):
        response = generate(client, material, count=1)

    assert response.status_code == 502, response.text
    assert response.json()["code"] == "LLM_INVALID_OUTPUT"
    assert listed(client, material) == []
    assert "repeats the instructions" in caplog.text
    assert "Question 1" not in caplog.text and "Do not mention" not in caplog.text


def test_referring_options_and_links_are_left_out_and_counted(
    client: TestClient, material: Material, model: Script
) -> None:
    model.answer = json.dumps(
        [
            item(1),
            item(2, options=["a", "b", "c", "Todas las anteriores."]),
            item(3, explanation="Ver http://notas.ejemplo.invalid"),
        ]
    )

    body = generate(client, material).json()

    assert len(body["items"]) == 1 and body["discarded"] == 2
    assert count(material.url, "practice_questions") == 1


def test_an_answer_with_only_refused_items_stores_nothing(
    client: TestClient, material: Material, model: Script
) -> None:
    model.answer = json.dumps([item(1, explanation="Ver www.ejemplo.invalid")])

    response = generate(client, material)

    assert response.status_code == 502, response.text
    assert response.json()["code"] == "LLM_INVALID_OUTPUT"
    assert listed(client, material) == []


def test_the_teacher_may_write_a_link_or_a_referring_option(
    client: TestClient, material: Material, model: Script
) -> None:
    question = first(client, material)
    body = edit_body(
        question,
        options=["a", "b", "c", "Todas las anteriores"],
        explanation="Ver https://docs.ejemplo.invalid",
    )

    response = client.put(
        f"/api/v1/subjects/{material.subject}/practice-questions/{question['id']}",
        headers=auth(client, material.owner),
        json=body,
    )

    assert response.status_code == 200, response.text
