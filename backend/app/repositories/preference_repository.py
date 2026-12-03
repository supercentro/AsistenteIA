"""All data access for the explanation preferences (change `student-learning-profile`).

Every statement carries the student: the routes never take a student identifier, so a preference of
another person can neither be read nor deleted from here. The syntax-tree test
`tests/unit/test_preference_delete_guard.py` requires it of every deletion.
"""

import uuid
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from app.models.preference import StudentSubjectPreference


class Choices(NamedTuple):
    """What a row holds, as plain values (no instance of the session travels)."""

    answer_length: str | None
    explanation_style: str | None


class StoredPreference(NamedTuple):
    answer_length: str | None
    explanation_style: str | None
    updated_at: datetime


class PreferenceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_choices(self, *, student_id: uuid.UUID, subject_id: uuid.UUID) -> Choices | None:
        row = self._session.execute(
            select(
                StudentSubjectPreference.answer_length, StudentSubjectPreference.explanation_style
            ).where(
                StudentSubjectPreference.student_id == student_id,
                StudentSubjectPreference.subject_id == subject_id,
            )
        ).first()
        return None if row is None else Choices(row[0], row[1])

    def get_stored(
        self, *, student_id: uuid.UUID, subject_id: uuid.UUID
    ) -> StoredPreference | None:
        row = self._session.execute(
            select(
                StudentSubjectPreference.answer_length,
                StudentSubjectPreference.explanation_style,
                StudentSubjectPreference.updated_at,
            ).where(
                StudentSubjectPreference.student_id == student_id,
                StudentSubjectPreference.subject_id == subject_id,
            )
        ).first()
        return None if row is None else StoredPreference(row[0], row[1], row[2])

    def upsert_choices(
        self,
        *,
        student_id: uuid.UUID,
        subject_id: uuid.UUID,
        answer_length: str | None,
        explanation_style: str | None,
    ) -> StoredPreference:
        """Replace both choices of the row, creating it when there is none.

        Two plain statements instead of `ON CONFLICT`, which the privilege inventory cannot read.
        Every writer of a new row holds the advisory lock of the student and the subject, so no two
        inserts of the same pair meet; a concurrent deletion of the row between the two statements
        only makes the update find nothing, and the insert then recreates it.
        """
        # A savepoint: a refused foreign key leaves the transaction usable for the caller.
        with self._session.begin_nested():
            stored = self._replace_existing(
                student_id, subject_id, answer_length, explanation_style
            )
            if stored is None:
                stored = self._insert_new(student_id, subject_id, answer_length, explanation_style)
        return stored

    def _replace_existing(
        self,
        student_id: uuid.UUID,
        subject_id: uuid.UUID,
        answer_length: str | None,
        explanation_style: str | None,
    ) -> StoredPreference | None:
        row = self._session.execute(
            update(StudentSubjectPreference)
            .where(
                StudentSubjectPreference.student_id == student_id,
                StudentSubjectPreference.subject_id == subject_id,
            )
            .values(
                answer_length=answer_length,
                explanation_style=explanation_style,
                updated_at=func.now(),
            )
            .returning(
                StudentSubjectPreference.answer_length,
                StudentSubjectPreference.explanation_style,
                StudentSubjectPreference.updated_at,
            )
        ).first()
        return None if row is None else StoredPreference(row[0], row[1], row[2])

    def _insert_new(
        self,
        student_id: uuid.UUID,
        subject_id: uuid.UUID,
        answer_length: str | None,
        explanation_style: str | None,
    ) -> StoredPreference:
        row = self._session.execute(
            insert(StudentSubjectPreference)
            .values(
                student_id=student_id,
                subject_id=subject_id,
                answer_length=answer_length,
                explanation_style=explanation_style,
            )
            .returning(
                StudentSubjectPreference.answer_length,
                StudentSubjectPreference.explanation_style,
                StudentSubjectPreference.updated_at,
            )
        ).one()
        return StoredPreference(row[0], row[1], row[2])

    def delete_for_student_subject(self, *, student_id: uuid.UUID, subject_id: uuid.UUID) -> bool:
        deleted = self._session.execute(
            delete(StudentSubjectPreference)
            .where(
                StudentSubjectPreference.student_id == student_id,
                StudentSubjectPreference.subject_id == subject_id,
            )
            .returning(StudentSubjectPreference.id)
        ).first()
        return deleted is not None

    def delete_all_for_student(self, student_id: uuid.UUID) -> int:
        deleted = self._session.execute(
            delete(StudentSubjectPreference)
            .where(StudentSubjectPreference.student_id == student_id)
            .returning(StudentSubjectPreference.id)
        ).all()
        return len(deleted)
