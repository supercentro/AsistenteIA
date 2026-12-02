"""`DELETE /users/me` (change `personal-data-erasure`, E3/E4). Fictitious accounts only.

The caller deletes their own account after confirming the current password. The database removes
the dependants (enrolments, conversations, messages, sources) with the account.
"""

import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models.user import UserRole
from tests.integration.helpers import (
    DEFAULT_PASSWORD,
    MakeUser,
    TestUser,
    bearer,
    build_app,
    insert_enrollment,
    insert_subject,
    login_token,
)
from tests.sql_support import count, insert_chunk, insert_document, run, scalar, unit_vector

ME = "/api/v1/users/me"
CONSENT = "/api/v1/users/me/consent"
CURRENT = "2026-10-v1"


def delete_me(
    client: TestClient,
    headers: dict[str, str] | None,
    body: Any = None,
    params: dict[str, str] | None = None,
) -> Any:
    """`TestClient.delete` cannot carry a body; `request` can."""
    return client.request("DELETE", ME, json=body, headers=headers, params=params)


def with_password(password: str = DEFAULT_PASSWORD) -> dict[str, str]:
    return {"password": password}


def signed_in(client: TestClient, user: TestUser) -> dict[str, str]:
    return bearer(login_token(client, user.email))


def add_conversation(
    url: str, student_id: str, subject_id: str, chunk_id: str | None = None
) -> str:
    """One conversation with a question, an answer and one source; returns the conversation id."""
    conversation, question, answer = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    run(
        url,
        "INSERT INTO conversations (id, student_id, subject_id) VALUES (:c, :s, :sub)",
        c=conversation,
        s=student_id,
        sub=subject_id,
    )
    for message, role in ((question, "user"), (answer, "assistant")):
        run(
            url,
            "INSERT INTO messages (id, conversation_id, role, content) "
            "VALUES (:m, :c, CAST(:r AS message_role), 'text')",
            m=message,
            c=conversation,
            r=role,
        )
    run(
        url,
        "INSERT INTO message_sources (message_id, chunk_id, document_filename, page_number, "
        "rank, score) VALUES (:m, :chunk, 'notes.pdf', 1, 1, 0.9)",
        m=answer,
        chunk=chunk_id,
    )
    return str(conversation)


def tables(url: str) -> dict[str, int]:
    names = [
        "users",
        "subjects",
        "enrollments",
        "documents",
        "document_chunks",
        "conversations",
        "messages",
        "message_sources",
    ]
    return {name: count(url, name) for name in names}


class Scene:
    """A teacher with one subject, a document with a chunk, and two enrolled students."""

    def __init__(self, url: str, make_user: MakeUser) -> None:
        self.url = url
        self.teacher = make_user("teacher@example.com", UserRole.TEACHER)
        self.ana = make_user("ana@example.com")
        self.bea = make_user("bea@example.com")
        self.subject = insert_subject(url, self.teacher.id)
        for student in (self.ana, self.bea):
            insert_enrollment(url, self.subject, student.id)
        document = insert_document(url, uuid.UUID(self.subject))
        insert_chunk(url, document, uuid.UUID(self.subject), embedding=unit_vector(0))
        chunk = str(scalar(url, "SELECT id FROM document_chunks LIMIT 1"))
        self.ana_conversation = add_conversation(url, self.ana.id, self.subject, chunk)
        self.bea_conversation = add_conversation(url, self.bea.id, self.subject, chunk)


@pytest.fixture
def scene(clean_db: str, make_user: MakeUser) -> Scene:
    return Scene(clean_db, make_user)


def exists(url: str, user_id: str) -> bool:
    return count(url, "users", "id = :id", id=user_id) == 1


# ---- the person deletes only their own account ---------------------------------------------------


def test_a_student_deletes_the_account_and_everything_that_depends_on_it(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    headers = signed_in(client, scene.ana)

    response = delete_me(client, headers, with_password())

    assert response.status_code == 204, response.text
    assert response.content == b""
    assert not exists(clean_db, scene.ana.id)
    for table, column in (("enrollments", "student_id"), ("conversations", "student_id")):
        assert count(clean_db, table, f"{column} = :id", id=scene.ana.id) == 0
    assert count(clean_db, "conversations") == 1
    assert count(clean_db, "messages") == 2 and count(clean_db, "message_sources") == 1
    assert count(clean_db, "subjects") == 1 and count(clean_db, "document_chunks") == 1
    assert count(clean_db, "documents") == 1


def test_no_row_of_any_table_refers_to_the_deleted_account(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    before = tables(clean_db)
    delete_me(client, signed_in(client, scene.ana), with_password())

    after = tables(clean_db)

    assert after["users"] == before["users"] - 1
    assert after["enrollments"] == before["enrollments"] - 1
    assert after["conversations"] == before["conversations"] - 1
    assert after["messages"] == before["messages"] - 2
    assert after["message_sources"] == before["message_sources"] - 1
    assert after["subjects"] == before["subjects"]
    assert after["documents"] == before["documents"]
    assert after["document_chunks"] == before["document_chunks"]


def test_without_a_token_nothing_is_deleted(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    before = tables(clean_db)

    response = delete_me(client, None, with_password())

    assert response.status_code == 401
    assert tables(clean_db) == before


def test_the_other_students_keep_their_account_enrolment_and_conversations(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    delete_me(client, signed_in(client, scene.ana), with_password())

    assert exists(clean_db, scene.bea.id)
    assert count(clean_db, "enrollments", "student_id = :id", id=scene.bea.id) == 1
    assert count(clean_db, "conversations", "id = :id", id=scene.bea_conversation) == 1
    me = client.get(ME, headers=signed_in(client, scene.bea))
    assert me.status_code == 200


@pytest.mark.parametrize("where", ["query", "body"])
def test_an_identifier_in_the_request_is_ignored(
    client: TestClient, scene: Scene, clean_db: str, where: str
) -> None:
    headers = signed_in(client, scene.ana)
    params = {"user_id": scene.bea.id, "id": scene.bea.id} if where == "query" else None
    body: dict[str, Any] = with_password()
    if where == "body":
        body.update({"user_id": scene.bea.id, "id": scene.bea.id})

    response = delete_me(client, headers, body, params)

    assert response.status_code == 204, response.text
    assert not exists(clean_db, scene.ana.id)
    assert exists(clean_db, scene.bea.id)


# ---- the current password ------------------------------------------------------------------------


def test_a_wrong_password_is_403_and_deletes_nothing(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    headers = signed_in(client, scene.ana)
    before = tables(clean_db)

    response = delete_me(client, headers, with_password("not-the-password-1"))

    assert response.status_code == 403
    assert response.json()["code"] == "PASSWORD_CONFIRMATION_FAILED"
    assert tables(clean_db) == before
    assert client.get(ME, headers=headers).status_code == 200  # the token keeps working


def test_another_accounts_password_is_refused(
    client: TestClient, make_user: MakeUser, scene: Scene, clean_db: str
) -> None:
    other = make_user("other@example.com", password="another-long-password-2")

    response = delete_me(client, signed_in(client, scene.ana), with_password(other.password))

    assert response.status_code == 403
    assert exists(clean_db, scene.ana.id) and exists(clean_db, other.id)


@pytest.mark.parametrize(
    "body",
    [
        None,
        {},
        {"password": ""},
        {"password": "x" * 129},
        {"password": 12345},
        {"password": None},
        {"password": ["a"]},
        ["password"],
    ],
    ids=["no-body", "empty-object", "empty", "too-long", "number", "null", "list", "array-body"],
)
def test_a_missing_or_invalid_password_is_422_and_is_never_echoed(
    client: TestClient, scene: Scene, clean_db: str, body: Any
) -> None:
    before = tables(clean_db)

    response = delete_me(client, signed_in(client, scene.ana), body)

    assert response.status_code == 422, response.text
    assert "x" * 129 not in response.text and "12345" not in response.text
    assert tables(clean_db) == before


def test_a_valid_password_of_the_maximum_length_is_accepted_by_the_validator(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    response = delete_me(client, signed_in(client, scene.ana), with_password("x" * 128))

    assert response.status_code == 403  # well formed, not theirs
    assert exists(clean_db, scene.ana.id)


# ---- attempts are limited per account ------------------------------------------------------------


def test_attempts_are_limited_per_account_and_a_correct_password_does_not_bypass_it(
    clean_db: str, make_user: MakeUser
) -> None:
    scene = Scene(clean_db, make_user)
    with TestClient(
        build_app(clean_db, account_delete_rate_limit="3/minute"), raise_server_exceptions=False
    ) as limited:
        ana, bea = signed_in(limited, scene.ana), signed_in(limited, scene.bea)
        for _ in range(3):
            assert delete_me(limited, ana, with_password("wrong-password-1")).status_code == 403

        blocked = delete_me(limited, ana, with_password("wrong-password-1"))
        right = delete_me(limited, ana, with_password())

        assert blocked.status_code == 429
        assert int(blocked.headers["Retry-After"]) >= 1
        assert right.status_code == 429  # every well formed request counts
        assert exists(clean_db, scene.ana.id)
        # another account is not limited by it
        assert delete_me(limited, bea, with_password()).status_code == 204


def test_a_request_with_an_invalid_body_does_not_use_an_attempt(
    clean_db: str, make_user: MakeUser
) -> None:
    scene = Scene(clean_db, make_user)
    with TestClient(
        build_app(clean_db, account_delete_rate_limit="2/minute"), raise_server_exceptions=False
    ) as limited:
        ana = signed_in(limited, scene.ana)
        for _ in range(5):
            assert delete_me(limited, ana, {"password": ""}).status_code == 422

        assert delete_me(limited, ana, with_password()).status_code == 204


def test_the_limit_is_per_account_not_per_address(clean_db: str, make_user: MakeUser) -> None:
    scene = Scene(clean_db, make_user)
    with TestClient(
        build_app(clean_db, account_delete_rate_limit="2/minute"), raise_server_exceptions=False
    ) as limited:
        ana, bea = signed_in(limited, scene.ana), signed_in(limited, scene.bea)
        statuses = [
            delete_me(limited, token, with_password("wrong-password-1")).status_code
            for token in (ana, bea, ana, bea, ana, bea)
        ]

        assert statuses == [403, 403, 403, 403, 429, 429]


# ---- consent and role ----------------------------------------------------------------------------


def test_withdrawn_consent_does_not_block_the_deletion(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    headers = signed_in(client, scene.ana)
    client.post(CONSENT, json={"consent_version": CURRENT}, headers=headers)
    assert client.delete(CONSENT, headers=headers).status_code == 200

    assert delete_me(client, headers, with_password()).status_code == 204
    assert not exists(clean_db, scene.ana.id)


def test_a_student_who_never_accepted_can_delete(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    assert delete_me(client, signed_in(client, scene.ana), with_password()).status_code == 204


def test_a_teacher_who_owns_a_subject_gets_409_and_nothing_changes(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    before = tables(clean_db)

    response = delete_me(client, signed_in(client, scene.teacher), with_password())

    assert response.status_code == 409, response.text
    assert tables(clean_db) == before
    assert client.get(ME, headers=signed_in(client, scene.teacher)).status_code == 200


def test_a_teacher_without_subjects_can_delete(
    client: TestClient, make_user: MakeUser, clean_db: str
) -> None:
    teacher = make_user("lonely@example.com", UserRole.TEACHER)

    assert delete_me(client, signed_in(client, teacher), with_password()).status_code == 204
    assert not exists(clean_db, teacher.id)


# ---- a deleted account cannot act ----------------------------------------------------------------


def test_the_old_token_is_401_including_to_delete_again(client: TestClient, scene: Scene) -> None:
    headers = signed_in(client, scene.ana)
    assert delete_me(client, headers, with_password()).status_code == 204

    assert client.get(ME, headers=headers).status_code == 401
    assert delete_me(client, headers, with_password()).status_code == 401


def test_the_same_email_registers_again_without_any_earlier_data(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    headers = signed_in(client, scene.ana)
    client.post(CONSENT, json={"consent_version": CURRENT}, headers=headers)
    delete_me(client, headers, with_password())

    registered = client.post(
        "/api/v1/auth/register",
        json={"name": "Ana", "email": scene.ana.email, "password": DEFAULT_PASSWORD},
    )

    assert registered.status_code == 201, registered.text
    new_id = registered.json()["id"]
    assert new_id != scene.ana.id
    profile = client.get(ME, headers=signed_in(client, scene.ana)).json()
    assert profile["consent_version"] is None and profile["consent_accepted_at"] is None
    assert count(clean_db, "enrollments", "student_id = :id", id=new_id) == 0
    assert count(clean_db, "conversations", "student_id = :id", id=new_id) == 0


def test_two_deletions_at_once_give_one_204_and_one_401(
    client: TestClient, scene: Scene, clean_db: str
) -> None:
    headers = signed_in(client, scene.ana)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(delete_me, client, headers, with_password()) for _ in range(2)]
        statuses = sorted(f.result().status_code for f in futures)

    assert statuses == [204, 401]
    assert not exists(clean_db, scene.ana.id)


# ---- statistics and logs -------------------------------------------------------------------------


def test_the_deletion_is_logged_with_the_identifier_only_and_after_the_commit(
    client: TestClient, scene: Scene, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    headers = signed_in(client, scene.ana)

    refused = delete_me(client, headers, with_password("wrong-password-1"))
    deleted = delete_me(client, headers, with_password())

    assert refused.status_code == 403 and deleted.status_code == 204
    lines = [r.getMessage() for r in caplog.records if "account deleted" in r.getMessage()]
    assert lines == [f"account deleted id={scene.ana.id}"]
    text = "\n".join(r.getMessage() for r in caplog.records)
    for forbidden in (scene.ana.email, DEFAULT_PASSWORD, "wrong-password-1", "$argon2", "Bearer"):
        assert forbidden not in text
