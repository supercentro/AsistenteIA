"""The chat with metering (change `llm-usage-metering`), over HTTP against the real database.

The model is a substitute that behaves like the Gemini service; no provider is called.
"""

import logging
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.errors import LLMUnavailableError
from app.models.user import UserRole
from app.rag.embedder import FakeEmbedder
from app.repositories.llm_usage_repository import LLMUsageRepository
from app.services.llm_service import FakeLLMService
from tests.integration.helpers import (
    MakeUser,
    bearer,
    build_app,
    insert_enrollment,
    insert_subject,
    login_token,
)
from tests.sql_support import insert_chunk, insert_document, run, scalar

CONTENT = "algebra equations formulas"
CONSENT = {"consent_version": "2026-10-v1"}
QUESTION = "algebra equations"


def rows(url: str) -> int:
    return int(str(scalar(url, "SELECT count(*) FROM llm_usage_events")))


@pytest.fixture
def scene(clean_db: str, make_user: MakeUser) -> dict[str, Any]:
    teacher = make_user("usage-teacher@example.com", UserRole.TEACHER)
    student = make_user("usage-student@example.com", UserRole.STUDENT)
    subject = insert_subject(clean_db, teacher.id)
    insert_enrollment(clean_db, subject, student.id)
    document = insert_document(clean_db, uuid.UUID(subject), "notes.pdf", "ready")
    vector = "[" + ",".join(repr(v) for v in FakeEmbedder().embed([CONTENT])[0]) + "]"
    insert_chunk(
        clean_db,
        document,
        uuid.UUID(subject),
        chunk_index=0,
        embedding=vector,
        content=CONTENT,
        page_number=1,
    )
    return {"url": clean_db, "student": student, "subject": subject}


def ask(scene: dict[str, Any], *, message: str = QUESTION, **overrides: object) -> Any:
    app = build_app(scene["url"], llm_backend="fake", **overrides)
    with TestClient(app, raise_server_exceptions=False) as client:
        headers = bearer(login_token(client, scene["student"].email))
        client.post("/api/v1/users/me/consent", json=CONSENT, headers=headers)
        return client.post(
            "/api/v1/chat",
            json={"subject_id": scene["subject"], "message": message},
            headers=headers,
        )


def test_off_by_default_the_table_receives_nothing(scene: dict[str, Any]) -> None:
    assert ask(scene).status_code == 200
    assert rows(scene["url"]) == 0


def test_one_answered_question_is_one_record_without_content(scene: dict[str, Any]) -> None:
    response = ask(scene, llm_usage_metering_enabled=True)

    assert response.status_code == 200
    assert rows(scene["url"]) == 1
    stored = str(scalar(scene["url"], "SELECT e::text FROM llm_usage_events e"))
    for forbidden in (QUESTION, CONTENT, str(scene["student"].id), str(scene["subject"])):
        assert forbidden not in stored
    assert "fake,success" in stored


def test_without_material_there_is_no_call_and_no_record(scene: dict[str, Any]) -> None:
    response = ask(scene, message="zzz qqq www", llm_usage_metering_enabled=True)

    assert response.json()["no_material"] is True
    assert rows(scene["url"]) == 0


def test_a_call_is_recorded_even_when_the_turn_is_then_refused(
    scene: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def generate_and_withdraw(self: object, *args: object) -> str:
        run(scene["url"], "DELETE FROM enrollments")
        return "respuesta [1]"

    monkeypatch.setattr(FakeLLMService, "generate", generate_and_withdraw)

    response = ask(scene, llm_usage_metering_enabled=True)

    assert response.status_code == 403
    assert rows(scene["url"]) == 1


def test_a_failure_to_record_leaves_the_answer_as_it_was(
    scene: dict[str, Any], monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def refuse(self: object, record: object) -> None:
        raise RuntimeError(f"boom {QUESTION}")

    monkeypatch.setattr(LLMUsageRepository, "add", refuse)

    with caplog.at_level(logging.WARNING):
        response = ask(scene, llm_usage_metering_enabled=True)

    assert response.status_code == 200 and response.json()["answer"]
    assert rows(scene["url"]) == 0
    assert "llm usage not recorded" in caplog.text and "boom" not in caplog.text


def test_a_model_failure_answers_as_without_metering_and_is_recorded(
    scene: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail(self: object, *args: object) -> str:
        raise LLMUnavailableError()

    monkeypatch.setattr(FakeLLMService, "generate", fail)

    without = ask(scene)
    assert rows(scene["url"]) == 0
    with_metering = ask(scene, llm_usage_metering_enabled=True)

    assert without.status_code == with_metering.status_code == 502
    assert without.json() == with_metering.json()
    assert "provider_error" in str(scalar(scene["url"], "SELECT outcome FROM llm_usage_events"))
