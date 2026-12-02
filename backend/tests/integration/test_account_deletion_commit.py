"""Commit refusal and repeated refusals of `DELETE /users/me` (change `personal-data-erasure`)."""

import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.integration.helpers import MakeUser
from tests.integration.test_account_deletion import (
    ME,
    Scene,
    delete_me,
    exists,
    signed_in,
    tables,
    with_password,
)
from tests.sql_support import count


@pytest.fixture
def scene(clean_db: str, make_user: MakeUser) -> Scene:
    return Scene(clean_db, make_user)


def test_a_refused_commit_is_an_error_deletes_nothing_and_logs_no_deletion(
    client: TestClient,
    scene: Scene,
    clean_db: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    headers = signed_in(client, scene.ana)
    before = tables(clean_db)

    def refuse(session: Any) -> None:
        session.rollback()
        raise RuntimeError("the database refused the commit")

    monkeypatch.setattr("app.api.v1.endpoints.users.commit_or_rollback", refuse)
    with caplog.at_level(logging.INFO):
        response = delete_me(client, headers, with_password())

    assert response.status_code == 500
    assert tables(clean_db) == before
    assert "account deleted" not in caplog.text
    monkeypatch.undo()
    assert client.get(ME, headers=headers).status_code == 200


def test_a_teacher_with_a_subject_is_refused_with_409_every_time(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    headers = signed_in(client, scene.teacher)

    first = delete_me(client, headers, with_password())
    second = delete_me(client, headers, with_password())

    assert (first.status_code, second.status_code) == (409, 409)
    assert first.json()["code"] == "CONFLICT"
    assert exists(clean_db, scene.teacher.id) and count(clean_db, "subjects") == 1
