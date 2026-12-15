"""Published practice questions, read by an enrolled student.

Change `student-practice-questions`. Every read takes the student and the subject, joins the
enrolment and keeps to `published` questions (`docs/base-standards.md` section 9.4). Read only.
"""

import uuid
from collections import defaultdict
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.models.practice import PracticeQuestion, PracticeQuestionSource, QuestionState
from app.models.subject import Enrollment


class StudentPracticeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def is_enrolled(self, *, student_id: uuid.UUID, subject_id: uuid.UUID) -> bool:
        statement = select(Enrollment.subject_id).where(
            Enrollment.student_id == student_id, Enrollment.subject_id == subject_id
        )
        return self._session.execute(statement).first() is not None

    def documents(
        self, *, student_id: uuid.UUID, subject_id: uuid.UUID
    ) -> list[tuple[uuid.UUID, str, int]]:
        """Documents with at least one published question, with how many."""
        statement = (
            select(Document.id, Document.filename, func.count())
            .join(PracticeQuestion, PracticeQuestion.document_id == Document.id)
            .join(Enrollment, Enrollment.subject_id == PracticeQuestion.subject_id)
            .where(
                Enrollment.student_id == student_id,
                PracticeQuestion.subject_id == subject_id,
                Document.subject_id == subject_id,
                PracticeQuestion.state == QuestionState.PUBLISHED,
            )
            .group_by(Document.id, Document.filename)
            .order_by(Document.filename, Document.id)
        )
        return [(row[0], row[1], row[2]) for row in self._session.execute(statement)]

    def questions(
        self, *, student_id: uuid.UUID, subject_id: uuid.UUID, document_id: uuid.UUID
    ) -> Sequence[tuple[PracticeQuestion, str]]:
        """Each published question of the document with the document's name."""
        statement = (
            select(PracticeQuestion, Document.filename)
            .join(Document, Document.id == PracticeQuestion.document_id)
            .join(Enrollment, Enrollment.subject_id == PracticeQuestion.subject_id)
            .where(
                Enrollment.student_id == student_id,
                PracticeQuestion.subject_id == subject_id,
                PracticeQuestion.document_id == document_id,
                Document.subject_id == subject_id,
                PracticeQuestion.state == QuestionState.PUBLISHED,
            )
            .order_by(PracticeQuestion.created_at, PracticeQuestion.id)
        )
        return [(row[0], row[1]) for row in self._session.execute(statement)]

    def sources(
        self, *, subject_id: uuid.UUID, question_ids: Sequence[uuid.UUID], length: int
    ) -> dict[uuid.UUID, list[tuple[int | None, str]]]:
        """Page and first characters of the fragments of questions already read as the
        caller's, by question, in the order of the document."""
        statement = (
            select(
                PracticeQuestionSource.question_id,
                PracticeQuestionSource.page_number,
                func.left(DocumentChunk.content, length),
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
