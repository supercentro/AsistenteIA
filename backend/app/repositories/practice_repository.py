"""Data access for the practice questions (change `practice-question-bank`).

Every method takes the teacher and the subject and joins `subjects.teacher_id`
(`docs/base-standards.md` section 9.4). Nothing here commits.
"""

import uuid
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.models.practice import PracticeQuestion, PracticeQuestionSource
from app.models.subject import Subject
from app.models.topic import DocumentTopic, DocumentTopicSet


@dataclass(frozen=True)
class Fragment:
    id: uuid.UUID
    page_number: int | None
    content: str


@dataclass(frozen=True)
class TopicSnapshot:
    title: str
    start_page: int
    end_page: int


class PracticeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def document(
        self, *, teacher_id: uuid.UUID, subject_id: uuid.UUID, document_id: uuid.UUID
    ) -> Document | None:
        statement = (
            select(Document)
            .join(Subject, Subject.id == Document.subject_id)
            .where(
                Document.id == document_id,
                Document.subject_id == subject_id,
                Subject.teacher_id == teacher_id,
            )
        )
        return self._session.execute(statement).scalar_one_or_none()

    def topic(
        self,
        *,
        teacher_id: uuid.UUID,
        subject_id: uuid.UUID,
        document_id: uuid.UUID,
        topic_id: uuid.UUID,
    ) -> TopicSnapshot | None:
        statement = (
            select(DocumentTopic.title, DocumentTopic.start_page, DocumentTopic.end_page)
            .join(DocumentTopicSet, DocumentTopicSet.document_id == DocumentTopic.document_id)
            .join(Subject, Subject.id == DocumentTopicSet.subject_id)
            .where(
                DocumentTopic.id == topic_id,
                DocumentTopicSet.document_id == document_id,
                DocumentTopicSet.subject_id == subject_id,
                Subject.teacher_id == teacher_id,
            )
        )
        row = self._session.execute(statement).one_or_none()
        return None if row is None else TopicSnapshot(row.title, row.start_page, row.end_page)

    def topics(
        self, *, teacher_id: uuid.UUID, subject_id: uuid.UUID, document_id: uuid.UUID
    ) -> list[tuple[uuid.UUID, str, int, int]]:
        statement = (
            select(
                DocumentTopic.id,
                DocumentTopic.title,
                DocumentTopic.start_page,
                DocumentTopic.end_page,
            )
            .join(DocumentTopicSet, DocumentTopicSet.document_id == DocumentTopic.document_id)
            .join(Subject, Subject.id == DocumentTopicSet.subject_id)
            .where(
                DocumentTopicSet.document_id == document_id,
                DocumentTopicSet.subject_id == subject_id,
                Subject.teacher_id == teacher_id,
            )
            .order_by(DocumentTopic.start_page, DocumentTopic.title)
        )
        rows = self._session.execute(statement)
        return [(row.id, row.title, row.start_page, row.end_page) for row in rows]

    def fragments(
        self,
        *,
        teacher_id: uuid.UUID,
        subject_id: uuid.UUID,
        document_id: uuid.UUID,
        pages: tuple[int, int] | None,
    ) -> list[Fragment]:
        statement = (
            select(DocumentChunk.id, DocumentChunk.page_number, DocumentChunk.content)
            .join(Subject, Subject.id == DocumentChunk.subject_id)
            .where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.subject_id == subject_id,
                Subject.teacher_id == teacher_id,
            )
            .order_by(DocumentChunk.chunk_index)
        )
        if pages is not None:
            statement = statement.where(DocumentChunk.page_number.between(*pages))
        return [Fragment(*row) for row in self._session.execute(statement)]

    def lock_document(self, document_id: uuid.UUID) -> None:
        """Serialise the writers of one document until the commit.

        An advisory lock: a row lock on `documents` would need an `UPDATE` privilege that the API
        role does not have.
        """
        self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"practice:{document_id}"},
        )

    def stored_count(
        self, *, teacher_id: uuid.UUID, subject_id: uuid.UUID, document_id: uuid.UUID
    ) -> int:
        statement = (
            select(func.count())
            .select_from(PracticeQuestion)
            .join(Subject, Subject.id == PracticeQuestion.subject_id)
            .where(
                PracticeQuestion.document_id == document_id,
                PracticeQuestion.subject_id == subject_id,
                Subject.teacher_id == teacher_id,
            )
        )
        return self._session.execute(statement).scalar_one()

    def add(self, question: PracticeQuestion, sources: Sequence[Fragment]) -> uuid.UUID:
        self._session.add(question)
        self._session.flush()
        self._session.add_all(
            PracticeQuestionSource(
                question_id=question.id, chunk_id=f.id, page_number=f.page_number
            )
            for f in sources
        )
        self._session.flush()
        return question.id

    def of_document(
        self, *, teacher_id: uuid.UUID, subject_id: uuid.UUID, document_id: uuid.UUID
    ) -> Sequence[PracticeQuestion]:
        statement = (
            select(PracticeQuestion)
            .join(Subject, Subject.id == PracticeQuestion.subject_id)
            .where(
                PracticeQuestion.document_id == document_id,
                PracticeQuestion.subject_id == subject_id,
                Subject.teacher_id == teacher_id,
            )
            .order_by(PracticeQuestion.created_at, PracticeQuestion.id)
        )
        return self._session.execute(statement).scalars().all()

    def locked(
        self, *, teacher_id: uuid.UUID, subject_id: uuid.UUID, question_id: uuid.UUID
    ) -> PracticeQuestion | None:
        """The question, held until the commit."""
        statement = (
            select(PracticeQuestion)
            .join(Subject, Subject.id == PracticeQuestion.subject_id)
            .where(
                PracticeQuestion.id == question_id,
                PracticeQuestion.subject_id == subject_id,
                Subject.teacher_id == teacher_id,
            )
            .with_for_update(of=PracticeQuestion)
        )
        return self._session.execute(statement).scalar_one_or_none()

    def sources(
        self, *, subject_id: uuid.UUID, question_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[tuple[int | None, str]]]:
        """Page and text of the fragments of questions already known to be the
        caller's, by question, in the order of the document."""
        statement = (
            select(
                PracticeQuestionSource.question_id,
                PracticeQuestionSource.page_number,
                DocumentChunk.content,
            )
            .join(DocumentChunk, DocumentChunk.id == PracticeQuestionSource.chunk_id)
            .where(
                PracticeQuestionSource.question_id.in_(question_ids),
                DocumentChunk.subject_id == subject_id,
            )
            .order_by(DocumentChunk.chunk_index)
        )
        found: dict[uuid.UUID, list[tuple[int | None, str]]] = defaultdict(list)
        for question_id, page, snippet in self._session.execute(statement):
            found[question_id].append((page, snippet))
        return found

    def save(self) -> None:
        """Send pending changes (the session does not flush by itself)."""
        self._session.flush()

    def delete(self, question: PracticeQuestion) -> None:
        self._session.execute(delete(PracticeQuestion).where(PracticeQuestion.id == question.id))
