"""A committed withdrawal stops the chat from then on (change `personal-data-erasure`).

Nothing of a new request reaches the provider, a turn in flight is not stored, and the persist
phase takes a shared lock on the user row, so it is serialised with the consent writes.
"""

import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.rag.embedder import FakeEmbedder
from app.services.rag_service import RAGService
from tests.integration.helpers import MakeUser, bearer
from tests.integration.test_chat_phases import (
    CONSENT,
    CONVERSATIONS,
    World,
    _ask,
    _install,
    _probe,
    token,
    world,
)
from tests.integration.test_consent_withdrawal import _wait_for_a_blocked_request
from tests.sql_support import scalar

__all__ = ["token", "world"]  # fixtures shared with the chat phase tests


def withdraw(client: TestClient, token: str) -> Any:
    return client.delete(CONSENT, headers=bearer(token))


class CountingLLM:
    def __init__(self) -> None:
        self.calls = 0

    async def generate(self, system_prompt: str, user_messages: list[dict[str, str]]) -> str:
        self.calls += 1
        return "probe answer"


def test_a_new_question_after_a_withdrawal_never_reaches_the_provider(
    client: TestClient, world: World, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    llm = CountingLLM()
    _install(monkeypatch, llm)
    assert withdraw(client, token).status_code == 200

    response = _ask(client, token, world)

    assert response.status_code == 403 and response.json()["code"] == "CONSENT_REQUIRED"
    assert llm.calls == 0
    assert world.stored() == (0, 0, 0)


def test_a_withdrawal_before_the_provider_call_stops_it(
    client: TestClient, world: World, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    llm = CountingLLM()
    _install(monkeypatch, llm)
    statuses: list[int] = []

    class WithdrawingEmbedder(FakeEmbedder):
        """The withdrawal arrives after the first check, while the request is still preparing."""

        def embed(self, texts: Any) -> list[list[float]]:
            statuses.append(withdraw(client, token).status_code)
            return super().embed(texts)

    client.app.state.embedder = WithdrawingEmbedder()  # type: ignore[attr-defined]

    response = _ask(client, token, world)

    assert statuses == [200]
    assert response.status_code == 403 and response.json()["code"] == "CONSENT_REQUIRED"
    assert llm.calls == 0
    assert world.stored() == (0, 0, 0)
    assert client.app.state.engine.pool.checkedout() == 0  # type: ignore[attr-defined]


def test_a_withdrawal_during_generation_stores_nothing(
    client: TestClient, world: World, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    statuses: list[int] = []
    probe = _probe(
        client, world, side_effect=lambda: statuses.append(withdraw(client, token).status_code)
    )
    _install(monkeypatch, probe)

    response = _ask(client, token, world)

    assert statuses == [200]
    assert response.status_code == 403 and response.json()["code"] == "CONSENT_REQUIRED"
    assert world.stored() == (0, 0, 0)
    # the extra check gave its connection back before the provider was called
    assert probe.seen == [{"checked_out": 0, "idle_in_transaction": 0}]


def test_reading_and_deleting_conversations_still_work(
    client: TestClient, world: World, token: str
) -> None:
    first = _ask(client, token, world)
    assert first.status_code == 200, first.text
    withdraw(client, token)
    headers = bearer(token)

    listed = client.get(CONVERSATIONS, headers=headers)
    deleted = client.delete(f"{CONVERSATIONS}/{first.json()['conversation_id']}", headers=headers)

    assert listed.status_code == 200
    assert deleted.status_code == 204
    assert world.stored() == (0, 0, 0)


def test_one_students_withdrawal_does_not_stop_another(
    client: TestClient, world: World, token: str, make_user: MakeUser
) -> None:
    other = make_user("other-phases@example.com")
    other_headers = bearer(
        client.post(
            "/api/v1/auth/login", json={"email": other.email, "password": other.password}
        ).json()["access_token"]
    )
    assert client.delete(CONSENT, headers=other_headers).status_code == 200

    assert _ask(client, token, world).status_code == 200


def test_a_withdrawal_waits_for_a_turn_that_is_being_stored(
    client: TestClient, world: World, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    entered, proceed = threading.Event(), threading.Event()
    original = RAGService._write_turn

    def paused(self: Any, *args: Any, **kwargs: Any) -> Any:
        entered.set()  # consent was checked under the lock and nothing is written yet
        assert proceed.wait(20)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(RAGService, "_write_turn", paused)
    with ThreadPoolExecutor(max_workers=2) as pool:
        chat = pool.submit(_ask, client, token, world)
        assert entered.wait(15)
        withdrawal = pool.submit(withdraw, client, token)
        try:
            _wait_for_a_blocked_request(world.url)
            assert not withdrawal.done() and not chat.done()
        finally:
            proceed.set()
        assert chat.result(timeout=15).status_code == 200
        assert withdrawal.result(timeout=15).status_code == 200

    assert world.stored() == (1, 2, 1)  # the turn came first, the withdrawal after it


def test_a_turn_being_stored_waits_for_a_withdrawal_and_is_refused(
    client: TestClient, world: World, token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = create_engine(world.url)
    try:
        with engine.connect() as other, ThreadPoolExecutor(max_workers=1) as pool:

            def uncommitted_withdrawal() -> None:
                other.execute(
                    text(
                        "UPDATE users SET consent_withdrawn_version = consent_version, "
                        "consent_version = NULL, consent_withdrawn_at = now() WHERE id = :id"
                    ),
                    {"id": world.student.id},
                )

            _install(monkeypatch, _probe(client, world, side_effect=uncommitted_withdrawal))
            chat = pool.submit(_ask, client, token, world)
            try:
                _wait_for_a_blocked_request(world.url)
                assert not chat.done()
            finally:
                other.commit()
            response = chat.result(timeout=15)
    finally:
        engine.dispose()

    assert response.status_code == 403 and response.json()["code"] == "CONSENT_REQUIRED"
    assert world.stored() == (0, 0, 0)
    assert (
        scalar(world.url, "SELECT consent_version FROM users WHERE id = :id", id=world.student.id)
        is None
    )
