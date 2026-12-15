"""All data access for saved practice (change `practice-assessment`).

Every statement carries the student: no route takes a student identifier, so an attempt of another
person can neither be read nor deleted from here. There is no update: a stored attempt never
changes.
"""

import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import Row, delete, func, insert, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.practice import PracticeQuestion, QuestionState
from app.models.practice_attempt import PracticeAttempt, PracticeAttemptAnswer
from app.models.subject import Enrollment


class NewAnswer(NamedTuple):
    question_id: uuid.UUID
    question_revision: int
    selected_option: int
    is_correct: bool
    topic_title: str | None
    topic_start_page: int | None
    topic_end_page: int | None


class StoredAttempt(NamedTuple):
    id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    created_at: datetime
    answered: int
    correct: int


AnswerHistoryRow = Row[uuid.UUID, uuid.UUID, str, str | None, bool, datetime, uuid.UUID]


class PracticeAttemptRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def is_enrolled(self, *, student_id: uuid.UUID, subject_id: uuid.UUID) -> bool:
        statement = select(Enrollment.subject_id).where(
            Enrollment.student_id == student_id, Enrollment.subject_id == subject_id
        )
        return self._session.execute(statement).first() is not None

    def has_document(self, *, subject_id: uuid.UUID, document_id: uuid.UUID) -> bool:
        statement = select(Document.id).where(
            Document.id == document_id, Document.subject_id == subject_id
        )
        return self._session.execute(statement).first() is not None

    def published_questions(
        self, *, subject_id: uuid.UUID, question_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, PracticeQuestion]:
        statement = select(PracticeQuestion).where(
            PracticeQuestion.subject_id == subject_id,
            PracticeQuestion.id.in_(question_ids),
            PracticeQuestion.state == QuestionState.PUBLISHED,
        )
        return {question.id: question for question in self._session.scalars(statement)}

    def id_of_key(self, *, student_id: uuid.UUID, attempt_key: uuid.UUID) -> uuid.UUID | None:
        statement = select(PracticeAttempt.id).where(
            PracticeAttempt.student_id == student_id, PracticeAttempt.attempt_key == attempt_key
        )
        return self._session.execute(statement).scalar_one_or_none()

    def add(
        self,
        *,
        student_id: uuid.UUID,
        subject_id: uuid.UUID,
        document_id: uuid.UUID,
        attempt_key: uuid.UUID,
        policy_version: str,
        answers: Sequence[NewAnswer],
    ) -> uuid.UUID:
        attempt_id = self._session.execute(
            insert(PracticeAttempt)
            .values(
                student_id=student_id,
                subject_id=subject_id,
                document_id=document_id,
                attempt_key=attempt_key,
                policy_version=policy_version,
            )
            .returning(PracticeAttempt.id)
        ).scalar_one()
        self._session.execute(
            insert(PracticeAttemptAnswer),
            [
                {
                    "attempt_id": attempt_id,
                    "position": position,
                    "question_id": answer.question_id,
                    "question_revision": answer.question_revision,
                    "selected_option": answer.selected_option,
                    "is_correct": answer.is_correct,
                    "topic_title": answer.topic_title,
                    "topic_start_page": answer.topic_start_page,
                    "topic_end_page": answer.topic_end_page,
                }
                for position, answer in enumerate(answers)
            ],
        )
        return attempt_id

    def delete_oldest_beyond(
        self, *, student_id: uuid.UUID, document_id: uuid.UUID, keep: int
    ) -> list[uuid.UUID]:
        """Delete every attempt of the student for the document but the newest `keep`."""
        beyond = (
            select(PracticeAttempt.id)
            .where(
                PracticeAttempt.student_id == student_id,
                PracticeAttempt.document_id == document_id,
            )
            .order_by(PracticeAttempt.created_at.desc(), PracticeAttempt.id.desc())
            .offset(keep)
        )
        deleted = self._session.execute(
            delete(PracticeAttempt)
            .where(PracticeAttempt.student_id == student_id, PracticeAttempt.id.in_(beyond))
            .returning(PracticeAttempt.id)
        ).all()
        return [row.id for row in deleted]

    def attempts(
        self,
        *,
        student_id: uuid.UUID,
        subject_id: uuid.UUID,
        attempt_id: uuid.UUID | None = None,
        document_id: uuid.UUID | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[StoredAttempt]:
        """Newest first, with the result counted from the stored answers."""
        statement = (
            select(
                PracticeAttempt.id,
                PracticeAttempt.document_id,
                Document.filename,
                PracticeAttempt.created_at,
                func.count(),
                func.count().filter(PracticeAttemptAnswer.is_correct),
            )
            .join(PracticeAttemptAnswer, PracticeAttemptAnswer.attempt_id == PracticeAttempt.id)
            .join(Document, Document.id == PracticeAttempt.document_id)
            .where(
                PracticeAttempt.student_id == student_id,
                PracticeAttempt.subject_id == subject_id,
            )
            .group_by(PracticeAttempt.id, Document.filename)
            .order_by(PracticeAttempt.created_at.desc(), PracticeAttempt.id.desc())
            .offset(offset)
        )
        if attempt_id is not None:
            statement = statement.where(PracticeAttempt.id == attempt_id)
        if document_id is not None:
            statement = statement.where(PracticeAttempt.document_id == document_id)
        if limit is not None:
            statement = statement.limit(limit)
        return [StoredAttempt(*row) for row in self._session.execute(statement)]

    def total(
        self,
        *,
        student_id: uuid.UUID,
        subject_id: uuid.UUID,
        document_id: uuid.UUID | None = None,
    ) -> int:
        statement = (
            select(func.count())
            .select_from(PracticeAttempt)
            .where(
                PracticeAttempt.student_id == student_id,
                PracticeAttempt.subject_id == subject_id,
            )
        )
        if document_id is not None:
            statement = statement.where(PracticeAttempt.document_id == document_id)
        return self._session.execute(statement).scalar_one()

    def answers(
        self, *, student_id: uuid.UUID, attempt_id: uuid.UUID
    ) -> Sequence[PracticeAttemptAnswer]:
        statement = (
            select(PracticeAttemptAnswer)
            .join(PracticeAttempt, PracticeAttempt.id == PracticeAttemptAnswer.attempt_id)
            .where(PracticeAttempt.student_id == student_id, PracticeAttempt.id == attempt_id)
            .order_by(PracticeAttemptAnswer.position)
        )
        return self._session.scalars(statement).all()

    def answer_history(
        self, *, student_id: uuid.UUID, subject_id: uuid.UUID
    ) -> Sequence[AnswerHistoryRow]:
        statement = (
            select(
                PracticeAttemptAnswer.question_id,
                PracticeAttempt.document_id,
                Document.filename,
                PracticeAttemptAnswer.topic_title,
                PracticeAttemptAnswer.is_correct,
                PracticeAttempt.created_at,
                PracticeAttempt.id,
            )
            .join(PracticeAttempt, PracticeAttempt.id == PracticeAttemptAnswer.attempt_id)
            .join(Document, Document.id == PracticeAttempt.document_id)
            .where(
                PracticeAttempt.student_id == student_id,
                PracticeAttempt.subject_id == subject_id,
            )
        )
        return self._session.execute(statement).all()

    def delete_one(
        self, *, student_id: uuid.UUID, subject_id: uuid.UUID, attempt_id: uuid.UUID
    ) -> bool:
        deleted = self._session.execute(
            delete(PracticeAttempt)
            .where(
                PracticeAttempt.student_id == student_id,
                PracticeAttempt.subject_id == subject_id,
                PracticeAttempt.id == attempt_id,
            )
            .returning(PracticeAttempt.id)
        ).first()
        return deleted is not None

    def delete_for_subject(self, *, student_id: uuid.UUID, subject_id: uuid.UUID) -> int:
        deleted = self._session.execute(
            delete(PracticeAttempt)
            .where(
                PracticeAttempt.student_id == student_id,
                PracticeAttempt.subject_id == subject_id,
            )
            .returning(PracticeAttempt.id)
        ).all()
        return len(deleted)

    def delete_all(self, *, student_id: uuid.UUID) -> int:
        deleted = self._session.execute(
            delete(PracticeAttempt)
            .where(PracticeAttempt.student_id == student_id)
            .returning(PracticeAttempt.id)
        ).all()
        return len(deleted)
