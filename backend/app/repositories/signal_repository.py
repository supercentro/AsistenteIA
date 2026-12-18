"""The one read of question text for teacher statistics (change `learning-difficulty-signals`).

Kept apart from the activity repository, which reads questions as `(student, time)` only. Every
query takes the teacher and the subject, joins `subjects.teacher_id` and counts only students
currently enrolled (`docs/base-standards.md` section 9.4). The text of a message exists only so the
service can derive facts from it: it is streamed, never kept, returned, stored or logged. Of a long
question only the parts that are read leave the database. An answer is reduced here, as it is read,
to the numbers it cites: none of its text goes further. Nothing is written.
"""

import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, NamedTuple, TypeVar

from sqlalchemy import ColumnElement, Select, case, func, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation, Message, MessageRole, MessageSource
from app.models.document import DocumentChunk
from app.models.subject import Enrollment, Subject
from app.repositories.student_eligibility_repository import is_eligible_at
from app.services.prompt_builder import mentioned_numbers
from app.services.signal_rules import MAX_READ_CHARS

SelectT = TypeVar("SelectT", bound=Select[*tuple[Any, ...]])

BATCH = 500


def _markers(answer: str) -> str:
    """All that is kept of an answer: the numbers it cites, read by the rule of the chat.

    `attribution_of` gives the same verdict on this as on the answer itself.
    """
    return "".join(f"[{number}]" for number in sorted(mentioned_numbers(answer)))


def _content_read() -> ColumnElement[str]:
    """Of a long question one character beyond each half that is read; anything else as stored."""
    half = MAX_READ_CHARS // 2 + 1
    return case(
        (
            (Message.role == MessageRole.USER) & (func.char_length(Message.content) > 2 * half),
            func.left(Message.content, half).concat(func.right(Message.content, half)),
        ),
        else_=Message.content,
    )


class CitedPlace(NamedTuple):
    rank: int
    document_id: uuid.UUID | None  # null once the document was deleted
    page_number: int | None  # of the fragment, null for files without pages


@dataclass(frozen=True)
class MessageFact:
    message_id: uuid.UUID
    conversation_id: uuid.UUID
    student_id: uuid.UUID
    role: MessageRole
    sent_at: datetime
    content: str = field(repr=False)  # never in a representation, so never in a log by accident


class SignalRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def sources(
        self, *, teacher_id: uuid.UUID, subject_id: uuid.UUID, start: datetime, end: datetime
    ) -> dict[uuid.UUID, tuple[CitedPlace, ...]]:
        """Sources of the answers in `[start, end)` by answer; no message text is read.

        One row per answer, with its sources as parallel arrays, which is much cheaper to bring
        back than one row per source. The aggregates of one query see the rows in the same order.
        """
        statement = self._scoped(
            select(
                MessageSource.message_id,
                func.array_agg(MessageSource.rank),
                func.array_agg(DocumentChunk.document_id),
                func.array_agg(DocumentChunk.page_number),
            )
            .select_from(Message)
            .join(MessageSource, MessageSource.message_id == Message.id)
            .outerjoin(DocumentChunk, DocumentChunk.id == MessageSource.chunk_id),
            teacher_id,
            subject_id,
            start,
            end,
        ).group_by(MessageSource.message_id)
        return {
            message_id: tuple(map(CitedPlace, ranks, documents, pages))
            for message_id, ranks, documents, pages in self._session.execute(statement)
        }

    def messages(
        self, *, teacher_id: uuid.UUID, subject_id: uuid.UUID, start: datetime, end: datetime
    ) -> Iterator[MessageFact]:
        """Messages in `[start, end)`, conversation by conversation and in time order, streamed."""
        statement = self._scoped(
            select(
                Message.id,
                Message.conversation_id,
                Conversation.student_id,
                Message.role,
                Message.created_at,
                _content_read(),
            ).select_from(Message),
            teacher_id,
            subject_id,
            start,
            end,
        ).order_by(Message.conversation_id, Message.created_at)
        result = self._session.execute(statement.execution_options(yield_per=BATCH))
        for message_id, conversation_id, student_id, role, sent_at, content in result:
            if MessageRole(role) is MessageRole.ASSISTANT:
                content = _markers(content)
            yield MessageFact(
                message_id=message_id,
                conversation_id=conversation_id,
                student_id=student_id,
                role=MessageRole(role),
                sent_at=sent_at,
                content=content,
            )

    @staticmethod
    def _scoped(
        statement: SelectT,
        teacher_id: uuid.UUID,
        subject_id: uuid.UUID,
        start: datetime,
        end: datetime,
    ) -> SelectT:
        """Messages of the window, of the teacher's subject, of enrolled students only, eligible
        and not earlier than their approval (change `activity-student-eligibility`)."""
        return (
            statement.join(Conversation, Conversation.id == Message.conversation_id)
            .join(Subject, Subject.id == Conversation.subject_id)
            .join(
                Enrollment,
                (Enrollment.subject_id == Conversation.subject_id)
                & (Enrollment.student_id == Conversation.student_id),
            )
            .where(
                Subject.id == subject_id,
                Subject.teacher_id == teacher_id,
                Message.created_at >= start,
                Message.created_at < end,
                is_eligible_at(Conversation.student_id, Message.created_at),
            )
        )
