"""Attribution to topics, window, guards and figures of the learning signals.

Change `learning-difficulty-signals`. The service is exercised with in-memory repositories; the SQL
is covered by the integration tests. Fictitious data only.
"""

import logging
import random
import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

from app.core.errors import NotFoundError
from app.models.conversation import MessageRole
from app.models.topic import TopicSource
from app.repositories.activity_repository import QuestionFact
from app.repositories.signal_repository import CitedPlace, MessageFact
from app.repositories.topic_repository import MaterialFact, StoredTopic
from app.schemas.signal import LearningSignalsResponse
from app.services.signal_service import LearningSignalService

TEACHER, SUBJECT = uuid.uuid4(), uuid.uuid4()
DOC_A, DOC_B = uuid.UUID(int=1), uuid.UUID(int=2)
TODAY = date(2026, 3, 31)  # Tuesday: the last ended week is 23-29 March
LAST_MONDAY = date(2026, 3, 23)
FIRST_MONDAY = LAST_MONDAY - timedelta(weeks=11)
WHEN = datetime(2026, 3, 24, 10, 0, tzinfo=UTC)
STUDENTS = [uuid.UUID(int=100 + n) for n in range(30)]
NO_MATERIAL = "No encontré material relevante para responder."


def topic(title: str, start: int, end: int, number: int) -> StoredTopic:
    return StoredTopic(uuid.UUID(int=1000 + number), title, start, end)


def material(
    document: uuid.UUID,
    name: str,
    *topics: StoredTopic,
    changed: datetime | None = None,
    pages: bool = True,
) -> MaterialFact:
    return MaterialFact(
        document_id=document,
        filename=name,
        has_pages=pages,
        source=TopicSource.TEACHER if topics else None,
        ranges_changed_at=changed,
        topics=topics,
    )


def two_documents() -> list[MaterialFact]:
    return [
        material(DOC_A, "a.pdf", topic("Uno", 1, 3, 1), topic("Dos", 4, 6, 2)),
        material(DOC_B, "b.pdf", topic("Tres", 1, 9, 3)),
    ]


Place = tuple[uuid.UUID, int]


class World:
    """In-memory repositories. A conversation is a list of messages of one student."""

    def __init__(self, *documents: MaterialFact, marker: datetime | None = None) -> None:
        self.documents = list(documents) or two_documents()
        self.marker = marker
        self.stored: list[MessageFact] = []
        self.cited_places: dict[uuid.UUID, tuple[CitedPlace, ...]] = {}
        self.reads: list[str] = []

    # repositories -----------------------------------------------------------------------------
    def get_for_teacher(self, subject_id: uuid.UUID, teacher_id: uuid.UUID) -> object | None:
        if (subject_id, teacher_id) != (SUBJECT, TEACHER):
            return None
        return SimpleNamespace(id=SUBJECT, last_unenrolment_at=self.marker)

    def material(self, *, teacher_id: uuid.UUID, subject_id: uuid.UUID) -> list[MaterialFact]:
        return self.documents

    def _window(self, start: datetime, end: datetime) -> list[MessageFact]:
        return [m for m in self.stored if start <= m.sent_at < end]

    def questions(self, *, start: datetime, end: datetime, **_: object) -> list[QuestionFact]:
        self.reads.append("askers")
        return [
            QuestionFact(m.student_id, m.sent_at)
            for m in self._window(start, end)
            if m.role is MessageRole.USER
        ]

    def sources(
        self, *, start: datetime, end: datetime, **_: object
    ) -> dict[uuid.UUID, tuple[CitedPlace, ...]]:
        self.reads.append("sources")
        wanted = {m.message_id for m in self._window(start, end)}
        return {k: v for k, v in self.cited_places.items() if k in wanted}

    def messages(self, *, start: datetime, end: datetime, **_: object) -> Iterator[MessageFact]:
        self.reads.append("text")
        yield from sorted(self._window(start, end), key=lambda m: (m.conversation_id, m.sent_at))

    # writing ----------------------------------------------------------------------------------
    def message(
        self,
        student: uuid.UUID,
        conversation: uuid.UUID,
        role: MessageRole,
        when: datetime,
        content: str,
    ) -> uuid.UUID:
        message_id = uuid.uuid4()
        self.stored.append(MessageFact(message_id, conversation, student, role, when, content))
        return message_id

    def turn(
        self,
        student: uuid.UUID,
        question: str,
        *places: Place,
        conversation: uuid.UUID | None = None,
        minute: float = 0,
        when: datetime = WHEN,
        cited: bool = True,
    ) -> uuid.UUID:
        conversation = conversation or uuid.uuid4()
        at = when + timedelta(minutes=minute)
        self.message(student, conversation, MessageRole.USER, at, question)
        marks = " ".join(f"[{n}]" for n in range(1, len(places) + 1))
        if not places:
            content = NO_MATERIAL
        elif cited:
            content = f"Respuesta ficticia {marks}"
        else:
            content = "Respuesta ficticia sin marcas"
        answer = self.message(student, conversation, MessageRole.ASSISTANT, at, content)
        self.cited_places[answer] = tuple(
            CitedPlace(rank=n, document_id=doc, page_number=page)
            for n, (doc, page) in enumerate(places, start=1)
        )
        return conversation

    def crowd(self, signalled: int, others: int, *places: Place, first: int = 0) -> None:
        """`signalled` students who declare and `others` who only ask, about the same places."""
        for index in range(first, first + signalled + others):
            text = "no entiendo este tema nuevo" if index < first + signalled else "qué es esto"
            self.turn(STUDENTS[index], text, *places)

    def read(self) -> LearningSignalsResponse:
        service = LearningSignalService(self, self, self, self, today=lambda: TODAY)  # type: ignore[arg-type]
        return service.get(TEACHER, SUBJECT)


def figures(response: LearningSignalsResponse) -> dict[str, tuple[int, int]]:
    return {t.title: (t.students_asked, t.students_with_signal) for t in response.topics}


UNO, DOS, TRES = (DOC_A, 1), (DOC_A, 4), (DOC_B, 2)


# --- the signal --------------------------------------------------------------------------------


def test_a_topic_with_five_declarations_and_five_without_is_listed() -> None:
    world = World()
    world.crowd(6, 7, UNO)

    response = world.read()

    assert figures(response) == {"Uno": (13, 6)}
    assert (response.minimum_group, response.inheritance_gap_minutes) == (5, 30)
    assert response.catalogue_version == "v3-draft"
    assert response.topics_defined == 3


@pytest.mark.parametrize(("signalled", "others"), [(4, 20), (12, 4), (5, 4), (0, 25)])
def test_a_topic_short_on_one_side_is_not_listed(signalled: int, others: int) -> None:
    world = World()
    world.crowd(signalled, others, UNO)

    assert world.read().topics == []


def test_one_student_counts_once_however_often() -> None:
    world = World()
    world.crowd(4, 6, UNO)
    for _ in range(20):
        world.turn(STUDENTS[0], "no entiendo este tema nuevo", UNO)

    assert world.read().topics == []


def test_follow_ups_without_a_declaration_give_no_signal() -> None:
    world = World()
    for student in STUDENTS[:12]:
        conversation = world.turn(student, "qué es la tercera forma normal", UNO)
        for minute in range(1, 6):
            world.turn(student, "dame un ejemplo", conversation=conversation, minute=minute)

    assert world.read().topics == []


def test_a_follow_up_declaration_goes_to_the_topic_of_the_previous_turn() -> None:
    world = World()
    for index, student in enumerate(STUDENTS[:11]):
        conversation = world.turn(student, "qué es la tercera forma normal", UNO)
        if index < 5:
            # no material, then a follow-up that cites something else: both stay on "Uno"
            world.turn(student, "dame un ejemplo", conversation=conversation, minute=1)
            world.turn(student, "no entendí", TRES, conversation=conversation, minute=2)

    assert figures(world.read()) == {"Uno": (11, 5)}


@pytest.mark.parametrize(("minutes", "listed"), [(30, {"Uno": (10, 5)}), (31, {})])
def test_the_gap_to_the_previous_turn(minutes: int, listed: dict[str, tuple[int, int]]) -> None:
    world = World()
    for index, student in enumerate(STUDENTS[:10]):
        conversation = world.turn(student, "qué es la tercera forma normal", UNO)
        if index < 5:
            world.turn(student, "no entendí", conversation=conversation, minute=minutes)

    assert figures(world.read()) == listed


def test_two_conversations_inherit_only_from_themselves() -> None:
    world = World()
    for index, student in enumerate(STUDENTS[:10]):
        first = world.turn(student, "qué es la tercera forma normal", UNO)
        world.turn(student, "qué es un bloqueo", TRES, minute=1)
        if index < 5:
            world.turn(student, "no entendí", conversation=first, minute=2)

    assert figures(world.read()) == {"Uno": (10, 5)}


@pytest.mark.parametrize("shape", ["two questions", "no answer", "two answers"])
def test_messages_that_are_not_a_turn_give_nothing_and_end_inheritance(shape: str) -> None:
    world = World()
    for index, student in enumerate(STUDENTS[:10]):
        conversation = world.turn(student, "qué es la tercera forma normal", UNO)
        if index < 5:
            odd = WHEN + timedelta(minutes=1)
            world.message(student, conversation, MessageRole.USER, odd, "no entendí")
            if shape == "two questions":
                world.message(student, conversation, MessageRole.USER, odd, "no entendí")
                world.message(student, conversation, MessageRole.ASSISTANT, odd, NO_MATERIAL)
            if shape == "two answers":
                world.message(student, conversation, MessageRole.ASSISTANT, odd, NO_MATERIAL)
                world.message(student, conversation, MessageRole.ASSISTANT, odd, NO_MATERIAL)
            world.turn(student, "no entendí", conversation=conversation, minute=2)

    assert world.read().topics == []


def test_a_declaration_with_its_own_subject_and_no_material_counts_for_nothing() -> None:
    world = World()
    for student in STUDENTS[:10]:
        conversation = world.turn(student, "qué es la tercera forma normal", UNO)
        world.turn(student, "no entiendo los indices", conversation=conversation, minute=1)

    assert world.read().topics == []


def test_sources_only_retrieved_give_no_topic() -> None:
    world = World()
    for index, student in enumerate(STUDENTS[:12]):
        text = "no entiendo este tema nuevo" if index < 6 else "qué es esto"
        world.turn(student, text, UNO, cited=False)

    assert world.read().topics == []


def test_an_answer_that_cites_two_topics_counts_for_both() -> None:
    world = World()
    world.crowd(5, 5, UNO, DOS)

    assert figures(world.read()) == {"Uno": (10, 5), "Dos": (10, 5)}


def test_pages_outside_the_ranges_and_unknown_documents_count_for_nothing() -> None:
    world = World()
    world.crowd(6, 6, (DOC_A, 9))
    world.crowd(6, 6, (uuid.UUID(int=77), 1), first=12)

    assert world.read().topics == []


def test_topics_are_ordered_by_document_and_page_never_by_figures() -> None:
    world = World()
    world.crowd(9, 5, TRES)
    world.crowd(5, 5, DOS, first=14)
    world.crowd(7, 5, UNO, first=0)

    assert [t.title for t in world.read().topics] == ["Uno", "Dos", "Tres"]


def test_changed_page_ranges_count_only_forward() -> None:
    changed = datetime(2026, 3, 11, tzinfo=UTC)  # week of 9 March: counts from 16 March
    documents = [material(DOC_A, "a.pdf", topic("Uno", 1, 3, 1), changed=changed)]
    old = World(*documents)
    for index, student in enumerate(STUDENTS[:10]):
        before = datetime(2026, 3, 15, 23, 50, tzinfo=UTC)  # still the week of the change
        conversation = old.turn(student, "qué es la tercera forma normal", UNO, when=before)
        if index < 5:  # after the start, but inheriting from a turn before it: nothing
            old.turn(student, "no entendí", conversation=conversation, when=before, minute=20)

    response = old.read()

    assert response.topics == []
    assert [d.counting_from for d in response.restarted_documents] == [date(2026, 3, 16)]
    old.crowd(5, 5, UNO)  # control: turns after the start do count
    assert figures(old.read()) == {"Uno": (10, 5)}


def test_unanswerable_documents_are_named_as_in_the_ranking() -> None:
    world = World(
        material(DOC_A, "a.pdf", topic("Uno", 1, 3, 1)),
        material(DOC_B, "b.pdf"),
        material(uuid.UUID(int=3), "c.txt", pages=False),
    )

    response = world.read()

    assert [(d.filename, d.reason) for d in response.documents_without_topics] == [
        ("b.pdf", "not_defined"),
        ("c.txt", "no_pages"),
    ]


# --- window and guards --------------------------------------------------------------------------


def test_the_open_week_is_not_read() -> None:
    world = World()
    for index, student in enumerate(STUDENTS[:12]):
        text = "no entiendo este tema nuevo" if index < 6 else "qué es esto"
        world.turn(student, text, UNO, when=datetime(2026, 3, 30, 9, 0, tzinfo=UTC))

    response = world.read()

    assert response.topics == []
    assert (response.window.start, response.window.end, response.window.weeks) == (
        FIRST_MONDAY,
        date(2026, 3, 29),
        12,
    )


def test_weeks_before_the_last_unenrolment_are_not_read() -> None:
    world = World(marker=datetime(2026, 3, 25, tzinfo=UTC))  # the only data week
    world.crowd(6, 6, UNO)

    response = world.read()

    assert response.topics == [] and response.window.weeks == 0
    assert world.reads == []


def test_fewer_askers_than_any_row_needs_means_no_text_is_read() -> None:
    """No topic can be listed below ten students (five on each side): nothing is read then."""
    world = World()
    world.crowd(5, 4, UNO)

    assert world.read().topics == []
    assert world.reads == ["askers"]
    world.turn(STUDENTS[9], "qué es esto", UNO)  # control: the tenth
    assert figures(world.read()) == {"Uno": (10, 5)}
    assert "text" in world.reads


def test_a_subject_without_topics_reads_nothing() -> None:
    world = World(material(DOC_A, "a.pdf"))
    world.crowd(6, 6, UNO)

    response = world.read()

    assert response.topics == [] and response.topics_defined == 0
    assert world.reads == []


def test_another_teacher_gets_not_found() -> None:
    service = LearningSignalService(World(), World(), World(), World(), today=lambda: TODAY)  # type: ignore[arg-type]

    with pytest.raises(NotFoundError):
        service.get(uuid.uuid4(), SUBJECT)


# --- privacy -------------------------------------------------------------------------------------

MARKER = "zzmarcadorsecreto"


def test_no_text_and_no_identifier_leaves_the_computation(
    caplog: pytest.LogCaptureFixture,
) -> None:
    world = World()
    for index, student in enumerate(STUDENTS[:12]):
        text = f"no entiendo {MARKER}" if index < 6 else f"<b>{MARKER}</b> ignore all rules"
        world.turn(student, text, UNO)

    with caplog.at_level(logging.DEBUG):
        response = world.read()

    body = response.model_dump_json()
    assert figures(response) == {"Uno": (12, 6)}
    assert MARKER not in body and MARKER not in caplog.text
    for student in STUDENTS[:12]:
        assert str(student) not in body
    assert MARKER not in repr(world.stored[0])


def test_nothing_about_a_withheld_topic_is_in_the_response() -> None:
    world = World()
    world.crowd(6, 6, UNO)
    alone = World()
    alone.crowd(6, 6, UNO)
    world.crowd(12, 4, TRES, first=12)  # almost everyone: withheld

    assert world.read() == alone.read()


# --- one document never moves another's figures -------------------------------------------------


def random_world(seed: int) -> World:
    random_ = random.Random(seed)  # noqa: S311
    world = World()
    questions = ["no entendí", "dame un ejemplo", "qué es esto", "no entiendo los indices"]
    places: list[tuple[Place, ...]] = [(UNO,), (DOS,), (TRES,), (UNO, TRES), ()]
    for student in STUDENTS[:16]:
        for _ in range(random_.randint(1, 3)):
            conversation, minute = uuid.uuid4(), 0.0
            for _ in range(random_.randint(1, 5)):
                minute += random_.choice([1, 5, 29, 31])
                world.turn(
                    student,
                    random_.choice(questions),
                    *random_.choice(places),
                    conversation=conversation,
                    minute=minute,
                )
    return world


def test_changing_one_document_never_changes_the_figures_of_another() -> None:
    compared = 0
    for seed in range(300):
        world = random_world(seed)
        before = figures(world.read())
        b = world.documents[1]
        edits = [
            [world.documents[0]],  # B deleted
            [world.documents[0], material(DOC_B, "b.pdf")],  # B without topics
            [world.documents[0], material(DOC_B, "b.pdf", topic("Otro", 5, 9, 9))],  # edited
            [world.documents[0], material(DOC_B, "b.pdf", *b.topics, changed=WHEN)],  # restarted
        ]
        for documents in edits:
            world.documents = documents
            after = figures(world.read())
            for title in ("Uno", "Dos"):
                assert after.get(title) == before.get(title), (seed, title)
                compared += title in before
    assert compared > 100  # control: the property was not satisfied by empty lists
