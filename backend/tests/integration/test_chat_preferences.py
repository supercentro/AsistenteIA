"""The chat with and without explanation preferences (change `student-learning-profile`).

A recording model replaces the provider: no external service is called. With nothing stored, or the
switch off, the turn must be the one of `main`; with a stored choice only the paragraph of the
system prompt changes, never the retrieval, the sources, the cost or the stored messages.
"""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.repositories.preference_repository import PreferenceRepository
from app.services.prompt_builder import PREFERENCE_PREAMBLE, PREFERENCE_SENTENCES
from tests.integration.helpers import MakeUser, bearer, build_app, insert_subject, login_token
from tests.integration.test_chat_phases import (
    CONSENT,
    CONSENT_VERSION,
    CONTENT,
    World,
    _ask,
    _install,
    world,
)
from tests.integration.test_preferences_api import one
from tests.sql_support import count, run

__all__ = ["world"]  # fixture shared with the chat phase tests


class RecordingLLM:
    def __init__(self) -> None:
        self.calls: list[tuple[str, list[dict[str, str]]]] = []

    async def generate(self, system_prompt: str, user_messages: list[dict[str, str]]) -> str:
        self.calls.append((system_prompt, user_messages))
        return "recorded answer [1]"


@pytest.fixture
def on_client(clean_db: str) -> Iterator[TestClient]:
    with TestClient(
        build_app(clean_db, student_preferences_enabled=True), raise_server_exceptions=False
    ) as client:
        yield client


@pytest.fixture
def off_client(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db), raise_server_exceptions=False) as client:
        yield client


def token_for(client: TestClient, world: World) -> str:
    value = login_token(client, world.student.email)
    client.post(CONSENT, json={"consent_version": CONSENT_VERSION}, headers=bearer(value))
    return value


def turn(
    client: TestClient, world: World, monkeypatch: pytest.MonkeyPatch, **extra: object
) -> tuple[Any, RecordingLLM]:
    llm = RecordingLLM()
    _install(monkeypatch, llm)
    return _ask(client, token_for(client, world), world, **extra), llm


def stored_prompt_free_view(response: Any) -> dict[str, Any]:
    body = dict(response.json())
    body.pop("conversation_id", None)
    body.pop("message_id", None)
    return body


def baseline_turn(
    world: World, clean_db: str, monkeypatch: pytest.MonkeyPatch
) -> tuple[Any, RecordingLLM]:
    """The same question asked with the capability off and nothing stored."""
    with TestClient(build_app(clean_db), raise_server_exceptions=False) as client:
        return turn(client, world, monkeypatch)


def set_choice(on_client: TestClient, world: World, **choices: str) -> None:
    headers = bearer(token_for(on_client, world))
    assert on_client.put(one(world.subject), json=choices, headers=headers).status_code == 200


# ---- nothing stored: today's turn ----------------------------------------------------------------


def test_with_nothing_stored_the_prompt_is_the_one_without_the_capability(
    world: World, clean_db: str, on_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    base, base_llm = baseline_turn(world, clean_db, monkeypatch)
    run(clean_db, "TRUNCATE conversations CASCADE")

    answer, llm = turn(on_client, world, monkeypatch)

    assert base.status_code == answer.status_code == 200
    assert llm.calls == base_llm.calls
    assert PREFERENCE_PREAMBLE not in llm.calls[0][0]


def test_with_the_switch_off_stored_rows_are_ignored(
    world: World,
    clean_db: str,
    on_client: TestClient,
    off_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_choice(on_client, world, answer_length="brief", explanation_style="with_examples")
    base, base_llm = turn(off_client, world, monkeypatch)
    run(clean_db, "DELETE FROM student_subject_preferences")
    run(clean_db, "TRUNCATE conversations CASCADE")
    clean_answer, clean_llm = turn(off_client, world, monkeypatch)

    assert base.status_code == 200 and clean_answer.status_code == 200
    assert base_llm.calls == clean_llm.calls
    assert PREFERENCE_PREAMBLE not in base_llm.calls[0][0]


# ---- a stored choice: only the paragraph changes -------------------------------------------------


@pytest.mark.parametrize(
    ("choices", "sentences"),
    [
        ({"answer_length": "brief"}, [PREFERENCE_SENTENCES["answer_length"]["brief"]]),
        (
            {"explanation_style": "step_by_step"},
            [PREFERENCE_SENTENCES["explanation_style"]["step_by_step"]],
        ),
        (
            {"answer_length": "detailed", "explanation_style": "with_examples"},
            [
                PREFERENCE_SENTENCES["answer_length"]["detailed"],
                PREFERENCE_SENTENCES["explanation_style"]["with_examples"],
            ],
        ),
    ],
)
def test_a_stored_choice_adds_only_its_sentences_and_changes_nothing_else(
    world: World,
    clean_db: str,
    on_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    choices: dict[str, str],
    sentences: list[str],
) -> None:
    base, base_llm = baseline_turn(world, clean_db, monkeypatch)
    base_sources = count(clean_db, "message_sources")
    base_view = stored_prompt_free_view(base)
    run(clean_db, "TRUNCATE conversations CASCADE")
    set_choice(on_client, world, **choices)

    answer, llm = turn(on_client, world, monkeypatch)

    assert answer.status_code == 200
    assert len(llm.calls) == 1  # one model call per turn
    system, messages = llm.calls[0]
    base_system, base_messages = base_llm.calls[0]
    assert PREFERENCE_PREAMBLE in system
    for sentence in sentences:
        assert sentence in system
    # Removing the paragraph gives exactly the prompt of a student who chose nothing.
    paragraph = "\n".join([PREFERENCE_PREAMBLE, *sentences])
    assert system.replace(paragraph + "\n\n", "", 1) == base_system
    assert messages == base_messages
    # The response body, the stored messages and sources are what they were.
    assert stored_prompt_free_view(answer) == base_view
    assert count(clean_db, "message_sources") == base_sources
    assert count(clean_db, "messages") == 2


def test_the_retrieval_does_not_depend_on_the_choice(
    world: World,
    clean_db: str,
    on_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[list[str]] = []
    embedder = on_client.app.state.embedder  # type: ignore[attr-defined]
    original = embedder.embed

    def spy(texts: list[str]) -> Any:
        seen.append(list(texts))
        return original(texts)

    monkeypatch.setattr(embedder, "embed", spy)
    turn(on_client, world, monkeypatch)
    run(clean_db, "TRUNCATE conversations CASCADE")
    set_choice(on_client, world, answer_length="brief", explanation_style="step_by_step")
    seen.clear()

    answer, _ = turn(on_client, world, monkeypatch)

    assert answer.status_code == 200
    assert seen == [[CONTENT]]  # the message alone, whatever the choice
    assert all("brief" not in text for batch in seen for text in batch)


def test_the_choice_of_another_student_or_another_subject_is_not_applied(
    world: World,
    clean_db: str,
    make_user: MakeUser,
    on_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    other = make_user("other-student@example.com")
    teacher_id = world.teacher.id
    second = insert_subject(clean_db, teacher_id, "Second")
    from tests.integration.helpers import insert_enrollment

    insert_enrollment(clean_db, world.subject, other.id)
    insert_enrollment(clean_db, second, world.student.id)
    other_headers = bearer(login_token(on_client, other.email))
    on_client.post(CONSENT, json={"consent_version": CONSENT_VERSION}, headers=other_headers)
    on_client.put(one(world.subject), json={"answer_length": "brief"}, headers=other_headers)
    own = bearer(token_for(on_client, world))
    on_client.put(one(second), json={"explanation_style": "with_examples"}, headers=own)

    answer, llm = turn(on_client, world, monkeypatch)

    assert answer.status_code == 200
    assert PREFERENCE_PREAMBLE not in llm.calls[0][0]


def test_without_material_the_model_is_never_called_whatever_the_choice(
    clean_db: str, make_user: MakeUser, on_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.models.user import UserRole
    from tests.integration.helpers import insert_enrollment

    teacher = make_user("empty-teacher@example.com", UserRole.TEACHER)
    student = make_user("empty-student@example.com")
    subject = insert_subject(clean_db, teacher.id, "Empty")
    insert_enrollment(clean_db, subject, student.id)
    headers = bearer(login_token(on_client, student.email))
    on_client.post(CONSENT, json={"consent_version": CONSENT_VERSION}, headers=headers)
    on_client.put(one(subject), json={"answer_length": "brief"}, headers=headers)
    llm = RecordingLLM()
    _install(monkeypatch, llm)

    answer = on_client.post(
        "/api/v1/chat", json={"subject_id": subject, "message": "anything"}, headers=headers
    )

    assert answer.status_code == 200
    assert answer.json()["no_material"] is True
    assert llm.calls == []


def test_a_withdrawal_refuses_the_chat_and_a_new_acceptance_applies_the_kept_choice(
    world: World, on_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_choice(on_client, world, answer_length="brief")
    value = token_for(on_client, world)
    headers = bearer(value)
    on_client.delete(CONSENT, headers=headers)
    llm = RecordingLLM()
    _install(monkeypatch, llm)

    refused = _ask(on_client, value, world)

    assert refused.status_code == 403
    assert llm.calls == []
    on_client.post(CONSENT, json={"consent_version": CONSENT_VERSION}, headers=headers)
    answer = _ask(on_client, value, world)
    assert answer.status_code == 200
    assert PREFERENCE_SENTENCES["answer_length"]["brief"] in llm.calls[0][0]


# ---- a failed read of the preferences is a failed turn -------------------------------------------


@pytest.mark.parametrize(
    ("error", "status"),
    [(RuntimeError("boom"), 500), (OperationalError("SELECT", {}, Exception("down")), 503)],
)
def test_a_failed_read_of_the_preferences_fails_the_turn_and_stores_nothing(
    world: World,
    on_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
    status: int,
) -> None:
    def fail(self: Any, **kwargs: Any) -> Any:
        raise error

    monkeypatch.setattr(PreferenceRepository, "get_choices", fail)

    answer, llm = turn(on_client, world, monkeypatch)

    assert answer.status_code == status
    assert llm.calls == []
    assert world.stored() == (0, 0, 0)


def test_the_table_is_not_read_when_the_switch_is_off(
    world: World, off_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(self: Any, **kwargs: Any) -> Any:
        raise AssertionError("the preferences were read with the switch off")

    monkeypatch.setattr(PreferenceRepository, "get_choices", forbidden)

    answer, llm = turn(off_client, world, monkeypatch)

    assert answer.status_code == 200
    assert len(llm.calls) == 1
