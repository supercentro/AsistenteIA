"""Progress of the saved practice over real HTTP against a Uvicorn process with the production
arguments (change `student-learning-progress`). Fictitious data; no model is called."""

import json
import uuid
from collections.abc import Iterator

import pytest

from tests.integration.test_student_practice_api import World, add_question, world
from tests.server_support import Reply, Server, login, request, running_server
from tests.sql_support import count

__all__ = ["world"]

CONSENT = "2026-12-v2"
SWITCHES = {
    "PRACTICE_QUESTIONS_ENABLED": "true",
    "STUDENT_PRACTICE_ENABLED": "true",
    "PRACTICE_HISTORY_ENABLED": "true",
    "PRACTICE_SAVE_RATE_LIMIT": "1000/minute",
}


def _server(url: str, **extra: str) -> Iterator[Server]:
    with running_server(url, LLM_BACKEND="fake", **SWITCHES, **extra) as server:
        yield server


@pytest.fixture(scope="module")
def on(migrated_db: str) -> Iterator[Server]:
    yield from _server(migrated_db, LEARNING_PROGRESS_ENABLED="true")


@pytest.fixture(scope="module")
def off(migrated_db: str) -> Iterator[Server]:
    yield from _server(migrated_db)


def _get(server: Server, path: str, token: str | None) -> Reply:
    return request(server, "GET", path, token)


def _post(server: Server, path: str, token: str, payload: object) -> Reply:
    return request(server, "POST", path, token, json.dumps(payload).encode())


def test_a_student_reads_the_progress_of_saved_practice_over_http(on: Server, world: World) -> None:
    questions = [add_question(world, f"Question {n}?", topic="Keys") for n in range(3)]
    token = login(on, world.student.email)
    base = f"/api/v1/subjects/{world.subject}"
    assert (
        _post(
            on,
            "/api/v1/users/me/consent",
            token,
            {"consent_version": CONSENT},
        ).status
        == 200
    )
    # `add_question` makes option 2 the correct one: 0 of 3, then 2 of 3, then 3 of 3.
    for picks in ([0, 0, 0], [2, 2, 0], [2, 2, 2]):
        answers = [
            {"question_id": str(q), "revision": 1, "selected_option": pick}
            for q, pick in zip(questions, picks, strict=True)
        ]
        saved = _post(
            on,
            f"{base}/practice/{world.document}/attempts",
            token,
            {"attempt_key": str(uuid.uuid4()), "answers": answers},
        )
        assert saved.status in (200, 201)
    before = count(world.url, "practice_attempts")

    evolution = _get(on, f"{base}/practice-evolution/{world.document}", token)
    overview = _get(on, "/api/v1/users/me/practice-overview?limit=20&offset=0", token)

    assert evolution.status == 200 and overview.status == 200
    body = evolution.json()
    assert isinstance(body, dict)
    assert [p["cumulative_percent"] for p in body["points"]] == [0, 67, 100]
    assert body["change_points"] == 100
    assert body["coverage"] == {"answered": 3, "published": 3}
    items = overview.json()
    assert isinstance(items, dict) and items["total"] == 1
    assert items["items"][0]["percent"] == 100
    # Reading wrote nothing.
    assert count(world.url, "practice_attempts") == before


def test_without_a_token_a_malformed_identifier_or_the_switch_nothing_is_served(
    on: Server, off: Server, world: World
) -> None:
    token = login(on, world.student.email)
    path = f"/api/v1/subjects/{world.subject}/practice-evolution/{world.document}"

    assert _get(on, path, None).status == 401
    assert (
        _get(on, f"/api/v1/subjects/{world.subject}/practice-evolution/not-a-uuid", token).status
        == 404
    )
    assert _get(on, "/api/v1/users/me/practice-overview?limit=101", token).status == 422
    assert _get(off, path, login(off, world.student.email)).status == 404
    assert (
        _get(off, "/api/v1/users/me/practice-overview", login(off, world.student.email)).status
        == 404
    )
