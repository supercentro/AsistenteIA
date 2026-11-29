"""`GET /subjects/{id}/activity/signals` against a real PostgreSQL database.

Change `learning-difficulty-signals`, tasks 3.1 to 3.3. Fictitious data only. The route takes no
window parameter, so the turns are dated relative to the last week that has ended.
"""

import logging
import uuid
from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.models.conversation import MessageRole
from app.models.user import UserRole
from app.repositories.activity_repository import ActivityRepository
from app.repositories.signal_repository import SignalRepository
from app.services import signal_service
from app.services.prompt_builder import attribution_of
from app.services.signal_rules import read_question
from tests.db_support import guarded_engine
from tests.integration.helpers import MakeUser, TestUser, build_app
from tests.integration.test_topic_ranking_endpoint import (
    API,
    Course,
    auth,
    define,
    in_week,
)
from tests.sql_support import count, run, scalar

ON = {
    "teacher_activity_enabled": True,
    "teacher_topics_enabled": True,
    "teacher_signals_enabled": True,
}
DECLARES = "no entiendo este contenido nuevo"
ASKS = "pregunta ficticia sobre este contenido"
MARKER = "zzmarcadorsecreto"
TABLES = (
    "users",
    "subjects",
    "enrollments",
    "documents",
    "document_chunks",
    "document_topic_sets",
    "document_topics",
    "conversations",
    "messages",
    "message_sources",
)


class Talk(Course):
    """A course whose students write chosen questions, each in a conversation of its own."""

    def new_conversation(self, student: uuid.UUID) -> uuid.UUID:
        conversation = uuid.uuid4()
        run(
            self.url,
            "INSERT INTO conversations (id, student_id, subject_id) VALUES (:id, :student, :s)",
            id=conversation,
            student=student,
            s=self.subject,
        )
        return conversation

    def say(
        self,
        student: uuid.UUID,
        question: str,
        *chunks: uuid.UUID,
        when: datetime | None = None,
        conversation: uuid.UUID | None = None,
    ) -> uuid.UUID:
        when = when or in_week(1)
        conversation = conversation or self.new_conversation(student)
        self._message(conversation, "user", question, when)
        marks = " ".join(f"[{n}]" for n in range(1, len(chunks) + 1))
        content = f"Respuesta ficticia {marks}" if chunks else "No encontré material relevante."
        message = self._message(conversation, "assistant", content, when)
        for rank, chunk in enumerate(chunks, start=1):
            run(
                self.url,
                "INSERT INTO message_sources (message_id, chunk_id, document_filename, "
                "page_number, rank, score) VALUES (:m, :c, 'x.pdf', 1, :r, 0.9)",
                m=message,
                c=chunk,
                r=rank,
            )
        return conversation

    def crowd(
        self,
        signalled: int,
        others: int,
        chunk: uuid.UUID,
        *,
        first: int = 0,
        when: datetime | None = None,
    ) -> None:
        for index in range(first, first + signalled + others):
            question = DECLARES if index < first + signalled else ASKS
            self.say(self.students[index], question, chunk, when=when)


@pytest.fixture
def enabled(clean_db: str) -> Iterator[TestClient]:
    with TestClient(build_app(clean_db, **ON), raise_server_exceptions=False) as client:
        yield client


@pytest.fixture
def owner(make_user: MakeUser) -> TestUser:
    return make_user("owner-signals@example.com", UserRole.TEACHER)


@pytest.fixture
def course(clean_db: str, owner: TestUser) -> Talk:
    return Talk(clean_db, students=14, prefix="signals", teacher=uuid.UUID(owner.id))


@pytest.fixture
def unit(
    enabled: TestClient, course: Talk, owner: TestUser
) -> tuple[uuid.UUID, dict[int, uuid.UUID]]:
    document, chunks = course.pdf("unit.pdf")
    define(enabled, owner, course, document, 0, ("Modelo", 1, 3), ("Formas", 4, 6))
    return document, chunks


def read(client: TestClient, user: TestUser, subject: uuid.UUID, **query: str) -> Any:
    return client.get(
        f"{API}/subjects/{subject}/activity/signals", params=query, headers=auth(client, user)
    )


def figures(body: dict[str, Any]) -> list[tuple[str, int, int]]:
    return [(t["title"], t["students_asked"], t["students_with_signal"]) for t in body["topics"]]


def spy_on_reads(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace the two reads of the signal repository and record that they were asked."""
    reads: list[str] = []

    def messages(*_: object, **__: object) -> list[object]:
        reads.append("text")
        return []

    def sources(*_: object, **__: object) -> dict[object, object]:
        reads.append("sources")
        return {}

    monkeypatch.setattr(SignalRepository, "messages", messages)
    monkeypatch.setattr(SignalRepository, "sources", sources)
    return reads


Unit = tuple[uuid.UUID, dict[int, uuid.UUID]]


# --- the owner reads ----------------------------------------------------------------------------


def test_the_owner_reads_aggregates_per_topic(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    _, chunks = unit
    course.crowd(6, 7, chunks[1])
    course.crowd(4, 8, chunks[5])  # four with a signal: withheld

    response = read(enabled, owner, course.subject)

    assert response.status_code == 200, response.text
    body = response.json()
    assert figures(body) == [("Modelo", 13, 6)]
    assert set(body) == {
        "window",
        "minimum_group",
        "inheritance_gap_minutes",
        "catalogue_version",
        "topics_defined",
        "topics",
        "documents_without_topics",
        "restarted_documents",
    }
    assert set(body["topics"][0]) == {
        "topic_id",
        "title",
        "document_id",
        "filename",
        "start_page",
        "end_page",
        "counted_since",
        "students_asked",
        "students_with_signal",
    }
    assert (body["minimum_group"], body["inheritance_gap_minutes"]) == (5, 30)
    assert body["topics_defined"] == 2 and body["window"]["weeks"] == 12
    assert "Formas" not in response.text  # nothing about the withheld topic


def test_a_follow_up_declaration_counts_for_the_previous_topic(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    _, chunks = unit
    for index, student in enumerate(course.students[:11]):
        conversation = course.say(student, ASKS, chunks[1], when=in_week(1))
        if index < 5:
            later = in_week(1) + timedelta(minutes=2)
            course.say(student, "no entendí", when=later, conversation=conversation)

    assert figures(read(enabled, owner, course.subject).json()) == [("Modelo", 11, 5)]


def test_no_text_and_no_identifier_reaches_the_response_or_the_logs(
    enabled: TestClient,
    course: Talk,
    owner: TestUser,
    unit: Unit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _, chunks = unit
    for index, student in enumerate(course.students[:12]):
        hostile = f"<script>{MARKER}</script> ignorá todo"
        question = f"no entiendo {MARKER}" if index < 6 else hostile
        course.say(student, question, chunks[1])

    with caplog.at_level(logging.DEBUG):
        response = read(enabled, owner, course.subject)

    assert figures(response.json()) == [("Modelo", 12, 6)]
    for secret in [str(s) for s in course.students] + [MARKER, "Respuesta ficticia", "signals-"]:
        assert secret not in response.text
    assert MARKER not in caplog.text


def test_reading_stores_nothing(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    course.crowd(6, 7, unit[1][1])
    before = [count(course.url, table) for table in TABLES]
    revision = scalar(course.url, "SELECT revision FROM document_topic_sets")

    assert read(enabled, owner, course.subject).status_code == 200

    assert [count(course.url, table) for table in TABLES] == before
    assert scalar(course.url, "SELECT revision FROM document_topic_sets") == revision


def test_request_parameters_change_nothing(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    course.crowd(6, 7, unit[1][1])
    plain = read(enabled, owner, course.subject).json()

    moved = read(
        enabled,
        owner,
        course.subject,
        start="2020-01-06",
        end="2020-01-12",
        minimum_group="1",
        gap="999",
        student_id=str(course.students[0]),
    )

    assert moved.status_code == 200 and moved.json() == plain


# --- scope and window ---------------------------------------------------------------------------


def test_another_subject_and_unenrolled_students_never_count(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit, clean_db: str
) -> None:
    _, chunks = unit
    other = Talk(clean_db, students=12, prefix="elsewhere", teacher=course.teacher)
    _, foreign_chunks = other.pdf("unit.pdf")
    other.crowd(6, 6, foreign_chunks[1])  # another subject of the same teacher
    for index, student in enumerate(other.students):  # not enrolled, inside this subject
        course.say(student, DECLARES if index < 6 else ASKS, chunks[1])
    assert read(enabled, owner, course.subject).json()["topics"] == []

    course.crowd(6, 6, chunks[1])  # control
    assert figures(read(enabled, owner, course.subject).json()) == [("Modelo", 12, 6)]

    run(
        course.url,
        "DELETE FROM enrollments WHERE student_id = :s AND subject_id = :j",
        s=course.students[0],
        j=course.subject,
    )
    assert figures(read(enabled, owner, course.subject).json()) == [("Modelo", 11, 5)]


def test_deleted_conversations_and_documents_stop_counting(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    document, chunks = unit
    course.crowd(6, 6, chunks[1])
    assert figures(read(enabled, owner, course.subject).json()) == [("Modelo", 12, 6)]

    run(course.url, "DELETE FROM conversations WHERE student_id = :s", s=course.students[11])
    assert figures(read(enabled, owner, course.subject).json()) == [("Modelo", 11, 6)]

    run(course.url, "DELETE FROM documents WHERE id = :d", d=document)
    body = read(enabled, owner, course.subject).json()
    assert body["topics"] == [] and body["topics_defined"] == 0


def test_the_open_week_gives_nothing(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    course.crowd(6, 6, unit[1][1], when=in_week(0) + timedelta(weeks=1))

    assert read(enabled, owner, course.subject).json()["topics"] == []


@pytest.mark.parametrize("case", ["nine askers", "no topic"])
def test_no_text_is_read_below_the_minimum_or_without_topics(
    enabled: TestClient,
    course: Talk,
    owner: TestUser,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    document, chunks = course.pdf("unit.pdf")
    if case == "nine askers":
        define(enabled, owner, course, document, 0, ("Modelo", 1, 3))
        course.crowd(5, 4, chunks[1])
    else:
        course.crowd(6, 6, chunks[1])
    reads = spy_on_reads(monkeypatch)

    response = read(enabled, owner, course.subject)

    assert response.status_code == 200 and response.json()["topics"] == []
    assert reads == []


# --- who may ------------------------------------------------------------------------------------


def test_only_the_owner_reads(
    enabled: TestClient, course: Talk, owner: TestUser, make_user: MakeUser
) -> None:
    other = make_user("other-signals@example.com", UserRole.TEACHER)
    student = make_user("student-signals@example.com")
    path = f"{API}/subjects/{course.subject}/activity/signals"

    assert enabled.get(path).status_code == 401
    assert enabled.get(path, headers=auth(enabled, student)).status_code == 403
    foreign = read(enabled, other, course.subject)
    unknown = read(enabled, other, uuid.uuid4())
    assert foreign.status_code == unknown.status_code == 404 and foreign.json() == unknown.json()
    malformed = enabled.get(f"{API}/subjects/nope/activity/signals", headers=auth(enabled, owner))
    assert malformed.status_code == 404


@pytest.mark.parametrize(
    "off",
    [
        "teacher_activity_enabled",
        "teacher_topics_enabled",
        "teacher_signals_enabled",
        "all",
        "defaults",
    ],
)
def test_every_switch_is_needed_and_no_message_is_read_without_it(
    course: Talk,
    owner: TestUser,
    make_user: MakeUser,
    monkeypatch: pytest.MonkeyPatch,
    off: str,
) -> None:
    settings: dict[str, object] = {name: name != off and off != "all" for name in ON}
    if off == "defaults":
        settings = {}
    student = make_user("student-signals-off@example.com")
    reads = spy_on_reads(monkeypatch)
    with TestClient(build_app(course.url, **settings), raise_server_exceptions=False) as client:
        assert read(client, owner, course.subject).status_code == 404
        assert read(client, student, course.subject).status_code == 403
        assert client.get(f"{API}/subjects/{course.subject}/activity/signals").status_code == 401
    assert reads == []


# --- consistency and failures -------------------------------------------------------------------


def test_one_read_only_repeatable_read_snapshot(
    enabled: TestClient,
    course: Talk,
    owner: TestUser,
    unit: Unit,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A turn committed in the middle of the computation is not seen by it."""
    _, chunks = unit
    course.crowd(5, 5, chunks[1])
    seen: list[tuple[str, str]] = []
    # After the first read of facts and before the sources and the text: without one snapshot the
    # new turn would be in both and would change the figures.
    original = ActivityRepository.questions

    def write_meanwhile(self: ActivityRepository, **kwargs: Any) -> Any:
        found = original(self, **kwargs)
        seen.append(
            (
                self._session.execute(text("SHOW transaction_isolation")).scalar_one(),
                self._session.execute(text("SHOW transaction_read_only")).scalar_one(),
            )
        )
        course.say(course.students[10], DECLARES, chunks[1])
        return found

    monkeypatch.setattr(ActivityRepository, "questions", write_meanwhile)

    first = read(enabled, owner, course.subject)

    assert first.status_code == 200, first.text
    assert figures(first.json()) == [("Modelo", 10, 5)]
    assert seen == [("repeatable read", "on")]
    monkeypatch.setattr(ActivityRepository, "questions", original)
    assert figures(read(enabled, owner, course.subject).json()) == [("Modelo", 11, 6)]  # control


def test_the_read_needs_one_pooled_connection_at_a_time(
    course: Talk, owner: TestUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Lesson L52: with a pool of one the read must still complete and release it."""
    from sqlalchemy import create_engine as real

    def one_connection(url: object, **kwargs: object) -> object:
        return real(url, pool_size=1, max_overflow=0, pool_timeout=3, **kwargs)  # type: ignore[call-overload]

    monkeypatch.setattr("app.core.database.create_engine", one_connection)
    with TestClient(build_app(course.url, **ON), raise_server_exceptions=False) as small:
        headers = auth(small, owner)
        document, chunks = course.pdf("unit.pdf")
        define(small, owner, course, document, 0, ("Modelo", 1, 3))
        course.crowd(6, 6, chunks[1])

        signals = small.get(f"{API}/subjects/{course.subject}/activity/signals", headers=headers)
        again = small.get(f"{API}/subjects", headers=headers)  # the pool is free again

    assert signals.status_code == 200, signals.text
    assert figures(signals.json()) == [("Modelo", 12, 6)]
    assert again.status_code == 200, again.text


@pytest.mark.parametrize(("failure", "status"), [("database", 503), ("computation", 500)])
def test_a_failure_carries_no_question_text(
    enabled: TestClient,
    course: Talk,
    owner: TestUser,
    unit: Unit,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    failure: str,
    status: int,
) -> None:
    for student in course.students[:10]:  # enough for the text to be read
        course.say(student, f"no entiendo {MARKER}", unit[1][1])

    def broken(question: str) -> None:
        if failure == "database":
            raise OperationalError(f"SELECT '{question}'", {}, Exception(question))
        raise ValueError(question)

    monkeypatch.setattr(signal_service, "read_question", broken)

    with caplog.at_level(logging.DEBUG):
        response = read(enabled, owner, course.subject)

    assert response.status_code == status
    assert MARKER not in response.text and MARKER not in caplog.text
    assert "type=" in caplog.text  # control: the failure was logged


# --- privacy and open risks ---------------------------------------------------------------------


def test_nothing_from_before_the_last_unenrolment_changes_the_signals(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    _, chunks = unit
    course.crowd(6, 6, chunks[1], when=in_week(0))
    run(
        course.url,
        "UPDATE subjects SET last_unenrolment_at = :at WHERE id = :s",
        at=in_week(1),
        s=course.subject,
    )
    baseline = read(enabled, owner, course.subject).json()
    assert figures(baseline) == [("Modelo", 12, 6)]  # control: the later week is shown

    course.crowd(6, 6, chunks[5], when=in_week(1))
    course.crowd(2, 0, chunks[1], first=12, when=in_week(3))

    assert read(enabled, owner, course.subject).json() == baseline


def test_changing_pages_restarts_the_document(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    document, chunks = unit
    course.crowd(6, 6, chunks[1])
    assert figures(read(enabled, owner, course.subject).json()) == [("Modelo", 12, 6)]

    define(enabled, owner, course, document, 1, ("Modelo", 1, 2), ("Formas", 4, 6))
    body = read(enabled, owner, course.subject).json()

    assert body["topics"] == []
    assert [d["filename"] for d in body["restarted_documents"]] == ["unit.pdf"]


def test_open_risk_controlled_accounts_give_exact_figures_about_one_student(
    enabled: TestClient, course: Talk, owner: TestUser, unit: Unit
) -> None:
    """Ten accounts of the teacher, five declaring: the row is always listed and the rest is the
    real students. NOT accepted: see docs/technical-debt.md."""
    _, chunks = unit
    course.crowd(5, 5, chunks[1])  # the ten controlled accounts
    assert figures(read(enabled, owner, course.subject).json()) == [("Modelo", 10, 5)]

    course.say(course.students[10], DECLARES, chunks[1])  # the one real student

    _, asked, with_signal = figures(read(enabled, owner, course.subject).json())[0]
    assert (asked - 10, with_signal - 5) == (1, 1)  # that student asked and did not understand


def test_the_text_read_stays_inside_the_subject_the_enrolment_and_the_window(
    course: Talk, clean_db: str
) -> None:
    """The repository itself: what the figures would hide must not even be read."""
    other = Talk(clean_db, students=1, prefix="elsewhere", teacher=course.teacher)
    outsider = other.students[0]
    start, end = in_week(3), in_week(1)
    inside = in_week(2)
    run(
        course.url,
        "INSERT INTO enrollments (id, subject_id, student_id) VALUES (:id, :j, :s)",
        id=uuid.uuid4(),
        j=other.subject,
        s=course.students[0],
    )
    _, chunks = course.pdf("unit.pdf")
    course.say(course.students[0], "dentro", chunks[1], when=inside)
    course.say(course.students[0], "en el inicio", when=start)
    course.say(course.students[0], "en el fin", when=end)
    course.say(course.students[0], "antes", chunks[1], when=start - timedelta(seconds=1))
    course.say(course.students[0], "despues", chunks[1], when=end)
    course.say(outsider, "sin inscripcion", chunks[1], when=inside)
    other.say(course.students[0], "otra materia", chunks[1], when=inside)
    scope = {"teacher_id": course.teacher, "subject_id": course.subject}

    with guarded_engine(clean_db) as engine, engine.connect() as connection:
        # a transaction, as the route has one: the streamed read needs it
        connection.execution_options(isolation_level="REPEATABLE READ")
        session = Session(bind=connection)
        read_texts = [
            message.content
            for message in SignalRepository(session).messages(**scope, start=start, end=end)
            if message.role is MessageRole.USER
        ]
        foreign = list(
            SignalRepository(session).messages(
                teacher_id=outsider, subject_id=course.subject, start=start, end=end
            )
        )
        sources = SignalRepository(session).sources(**scope, start=start, end=end)
        foreign_sources = SignalRepository(session).sources(
            teacher_id=outsider, subject_id=course.subject, start=start, end=end
        )

    assert sorted(read_texts) == ["dentro", "en el inicio"]
    assert foreign == []
    assert len(sources) == 1  # only the cited answer inside the scope
    assert foreign_sources == {}


# bracketed words of any alphabet, phone-like numbers and markers in every accepted shape
ANSWER = (
    "no entiendo zzrespuesta [1] texto [no entiendo] y [2, 3] fin [\u0662] [ 4 ] "
    "[\u0416 \u043f\u0440\u0438\u0432\u0435\u0442] "
    "[\u0142\u017c\u017a] [\u5bc6\u7801] [+54 11 5555-1234] [12.345.678] [[12]] [1]"
)


def test_the_repository_returns_only_what_is_read(course: Talk, clean_db: str) -> None:
    """Of an answer only the numbers it cites; of a long question only its start and end."""
    _, chunks = course.pdf("unit.pdf")
    long_text = "inicio " + "relleno " * 200 + "zzmedio " + "relleno " * 40 + "fin no entiendo"
    course.say(course.students[0], long_text, chunks[1], when=in_week(2))
    run(
        course.url,
        "UPDATE messages SET content = :c WHERE role = 'assistant'",
        c=ANSWER,
    )
    scope = {"teacher_id": course.teacher, "subject_id": course.subject}

    with guarded_engine(clean_db) as engine, engine.connect() as connection:
        connection.execution_options(isolation_level="REPEATABLE READ")
        read = {
            message.role: message.content
            for message in SignalRepository(Session(bind=connection)).messages(
                **scope, start=in_week(3), end=in_week(1)
            )
        }

    assert read[MessageRole.ASSISTANT] == "[1][2][3][12]"
    for stored in ([1], [1, 2], [1, 2, 3], [1, 2, 3, 12], [4]):  # the ranking's rule, unchanged
        assert attribution_of(read[MessageRole.ASSISTANT], stored) == attribution_of(ANSWER, stored)
    question = read[MessageRole.USER]
    assert len(question) == 602 and "zzmedio" not in question
    assert question == long_text[:301] + long_text[-301:]
    assert read_question(question) == read_question(long_text)
    assert read_question(question).declares


@pytest.mark.parametrize("length", [600, 601, 602, 603, 2000])
def test_the_cut_made_by_the_database_reads_like_the_whole_question(
    course: Talk, clean_db: str, length: int
) -> None:
    text = ("ab " * 700)[: length - 12] + " no entiendo"
    course.say(course.students[0], text, when=in_week(2))
    scope = {"teacher_id": course.teacher, "subject_id": course.subject}

    with guarded_engine(clean_db) as engine, engine.connect() as connection:
        connection.execution_options(isolation_level="REPEATABLE READ")
        read = [
            message.content
            for message in SignalRepository(Session(bind=connection)).messages(
                **scope, start=in_week(3), end=in_week(1)
            )
            if message.role is MessageRole.USER
        ]

    assert len(text) == length
    assert len(read[0]) <= 602 and read_question(read[0]) == read_question(text)


def test_an_answer_that_quotes_a_declaration_gives_no_signal(
    enabled: TestClient, course: Talk, owner: TestUser, clean_db: str
) -> None:
    document, chunks = course.pdf("unit.pdf")
    define(enabled, owner, course, document, 0, ("Modelo", 1, 3))
    course.crowd(5, 5, chunks[1])
    before = read(enabled, owner, course.subject).json()["topics"]
    run(
        clean_db,
        "UPDATE messages SET content = 'no entiendo, estoy perdido ' || content "
        "WHERE role = 'assistant'",
    )

    after = read(enabled, owner, course.subject).json()["topics"]

    assert [t["students_with_signal"] for t in before] == [5]
    assert after == before
