"""Topics worth reviewing, for the owning teacher (change `learning-difficulty-signals`).

Experimental. A student has a signal for a topic when a question of theirs that belongs to it says
something did not work out or asks to be told again (`signal_rules`). It is a thing to check with
the class, never a finding: the catalogue and its rules are not validated pedagogically, they miss
many ways of saying it, and they can count students who meant something else.

Computed on read and stored nowhere, with the rules of the topic ranking: only ended weeks, at most
`MAX_WEEKS`, only after the last unenrolment, only students currently enrolled, and a document whose
page ranges changed counts only the weeks after the change. No request parameter moves any of this.
A topic is listed only with at least five students on each side. **The figures are not anonymous**:
with accounts of its own, or by comparing reads, a teacher can learn about one student (open risks,
docs/technical-debt.md).

The text of a question is turned into two facts as it is read and is not kept. The state per student
exists only inside one call and only aggregates leave it (`docs/base-standards.md` section 8).
"""

import uuid
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator
from datetime import UTC, date, datetime, timedelta
from itertools import groupby

from app.core.errors import NotFoundError
from app.models.conversation import MessageRole
from app.repositories.activity_repository import ActivityRepository
from app.repositories.signal_repository import CitedPlace, MessageFact, SignalRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.topic_repository import MaterialFact, TopicRepository
from app.schemas.activity import ActivityWindow
from app.schemas.signal import LearningSignalsResponse, SignalTopic
from app.schemas.topic import DocumentWithoutTopics, RestartedDocument
from app.services.activity_service import (
    ended_weeks_today,
    first_week_after,
    whole_weeks,
)
from app.services.prompt_builder import attribution_of
from app.services.signal_catalogue import VERSION
from app.services.signal_rules import (
    INHERITANCE_GAP,
    MINIMUM_PER_SIDE,
    Turn,
    attribute,
    can_be_listed,
    read_question,
)
from app.services.subject_service import SUBJECT_NOT_FOUND_MESSAGE

_Students = dict[uuid.UUID, set[uuid.UUID]]  # topic -> students


def _utc_today() -> date:
    return ended_weeks_today(datetime.now(UTC))


def _midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


class _Material:
    """The topics of a subject, and which of them an answer cited."""

    def __init__(self, documents: list[MaterialFact], first: date) -> None:
        self.documents = documents
        self.starts = {
            document.document_id: (
                first
                if document.ranges_changed_at is None
                else max(first, first_week_after(document.ranges_changed_at))
            )
            for document in documents
        }
        self._with_topics = {d.document_id: d for d in documents if d.topics}

    def __bool__(self) -> bool:
        return bool(self._with_topics)

    def cited(self, answer: MessageFact, sources: tuple[CitedPlace, ...]) -> frozenset[uuid.UUID]:
        """Topics of the cited pages, by the rule of the topic ranking."""
        if attribution_of(answer.content, [source.rank for source in sources]) != "cited":
            return frozenset()
        found: set[uuid.UUID] = set()
        for source in sources:
            if source.document_id is None or source.page_number is None:
                continue
            document = self._with_topics.get(source.document_id)
            if document is None or answer.sent_at < _midnight(self.starts[document.document_id]):
                continue
            found.update(
                topic.id
                for topic in document.topics
                if topic.start_page <= source.page_number <= topic.end_page
            )
        return frozenset(found)


class LearningSignalService:
    def __init__(
        self,
        subjects: SubjectRepository,
        activity: ActivityRepository,
        topics: TopicRepository,
        signals: SignalRepository,
        *,
        today: Callable[[], date] = _utc_today,
    ) -> None:
        self._subjects = subjects
        self._activity = activity
        self._topics = topics
        self._signals = signals
        self._today = today

    def get(self, teacher_id: uuid.UUID, subject_id: uuid.UUID) -> LearningSignalsResponse:
        subject = self._subjects.get_for_teacher(subject_id, teacher_id)
        if subject is None:
            raise NotFoundError(SUBJECT_NOT_FOUND_MESSAGE)  # same answer as an unknown subject
        first, last, weeks = whole_weeks(self._today(), subject.last_unenrolment_at)
        material = _Material(
            self._topics.material(teacher_id=teacher_id, subject_id=subject_id), first
        )
        listed: list[SignalTopic] = []
        # With no whole week, or no topic in the subject, no message is read at all. With fewer
        # students asking than any listed topic needs (five on each side), no text is.
        if weeks and material:
            scope = {"teacher_id": teacher_id, "subject_id": subject_id}
            since, until = _midnight(first), _midnight(first + timedelta(days=7 * weeks))
            askers = {
                q.student_id for q in self._activity.questions(**scope, start=since, end=until)
            }
            if len(askers) >= 2 * MINIMUM_PER_SIDE:
                sources = self._signals.sources(**scope, start=since, end=until)
                messages = self._signals.messages(**scope, start=since, end=until)
                listed = self._listed(material, *self._count(material, sources, messages))
        return LearningSignalsResponse(
            window=ActivityWindow(
                start=first if weeks else last + timedelta(days=1),
                end=last,
                granularity="week",
                weeks=weeks,
            ),
            minimum_group=MINIMUM_PER_SIDE,
            inheritance_gap_minutes=INHERITANCE_GAP // timedelta(minutes=1),
            catalogue_version=VERSION,
            topics_defined=sum(len(document.topics) for document in material.documents),
            topics=listed,
            documents_without_topics=[
                DocumentWithoutTopics(
                    document_id=document.document_id,
                    filename=document.filename,
                    reason="not_defined" if document.has_pages else "no_pages",
                )
                for document in material.documents
                if not document.topics
            ],
            restarted_documents=[
                RestartedDocument(
                    document_id=document.document_id,
                    filename=document.filename,
                    counting_from=material.starts[document.document_id],
                )
                for document in material.documents
                if document.topics and material.starts[document.document_id] > first
            ],
        )

    @classmethod
    def _count(
        cls,
        material: _Material,
        sources: dict[uuid.UUID, tuple[CitedPlace, ...]],
        messages: Iterable[MessageFact],
    ) -> tuple[_Students, _Students]:
        """Per topic, the students who asked about it and those with a signal."""
        asked: _Students = defaultdict(set)
        signalled: _Students = defaultdict(set)
        for _, conversation in groupby(messages, key=lambda m: m.conversation_id):
            read = list(cls._turns(material, sources, conversation))
            student = read[0][0]  # a conversation belongs to one student
            turns = [turn for _, turn in read]
            for turn, found in zip(turns, attribute(turns), strict=True):
                for topic_id in found:
                    asked[topic_id] |= {student}  # `.add` reads as `session.add` to the inventory
                    if turn is not None and turn.declares:
                        signalled[topic_id] |= {student}
        return asked, signalled

    @staticmethod
    def _turns(
        material: _Material,
        sources: dict[uuid.UUID, tuple[CitedPlace, ...]],
        conversation: Iterator[MessageFact],
    ) -> Iterator[tuple[uuid.UUID, Turn[uuid.UUID] | None]]:
        """The messages of one time are a turn when they are one question and one answer."""
        for sent_at, group in groupby(conversation, key=lambda m: m.sent_at):
            messages = list(group)
            questions = [m for m in messages if m.role is MessageRole.USER]
            answers = [m for m in messages if m.role is MessageRole.ASSISTANT]
            if len(messages) != 2 or len(questions) != 1 or len(answers) != 1:
                yield messages[0].student_id, None
                continue
            reading = read_question(questions[0].content)
            yield (
                questions[0].student_id,
                Turn(
                    asked_at=sent_at,
                    declares=reading.declares,
                    context_dependent=reading.context_dependent,
                    cited=material.cited(answers[0], sources.get(answers[0].message_id, ())),
                ),
            )

    @staticmethod
    def _listed(material: _Material, asked: _Students, signalled: _Students) -> list[SignalTopic]:
        """Ordered by document and page, never by the figures."""
        eligible = [
            (document, topic)
            for document in material.documents
            for topic in document.topics
            if can_be_listed(len(asked.get(topic.id, ())), len(signalled.get(topic.id, ())))
        ]
        eligible.sort(
            key=lambda item: (
                item[0].filename,
                str(item[0].document_id),
                item[1].start_page,
                item[1].title,
                str(item[1].id),
            )
        )
        return [
            SignalTopic(
                topic_id=topic.id,
                title=topic.title,
                document_id=document.document_id,
                filename=document.filename,
                start_page=topic.start_page,
                end_page=topic.end_page,
                counted_since=material.starts[document.document_id],
                students_asked=len(asked[topic.id]),
                students_with_signal=len(signalled[topic.id]),
            )
            for document, topic in eligible
        ]
