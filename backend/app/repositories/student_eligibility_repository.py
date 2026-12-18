"""Eligibility of students for the aggregates a teacher reads (change
`activity-student-eligibility`, finding F8).

Two parts. The conditions are the one definition of "an eligible student", applied by every query
that counts students for a teacher (`ActivityRepository`, `SignalRepository`); a read that belongs
to a student never uses them. The repository writes the table for the operator commands: it is
used only by the command-line role, the application role holds no write privilege on it.
"""

import uuid
from collections.abc import Collection
from typing import Any

from sqlalchemy import ColumnElement, delete, exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.student_eligibility import StudentMetricsEligibility
from app.models.user import User, UserRole


def is_eligible(student_id: Any) -> ColumnElement[bool]:
    """The student has been approved (any time): for the count of enrolled students."""
    return exists().where(StudentMetricsEligibility.student_id == student_id)


def is_eligible_at(student_id: Any, at: Any) -> ColumnElement[bool]:
    """The student had been approved when `at` happened: activity counts from the approval."""
    return exists().where(
        StudentMetricsEligibility.student_id == student_id,
        at >= StudentMetricsEligibility.approved_at,
    )


class StudentEligibilityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def students_by_email(self, emails: Collection[str]) -> dict[str, uuid.UUID]:
        """The accounts with role `student` among these emails; any other email is absent."""
        statement = select(User.email, User.id).where(
            User.email.in_(list(emails)), User.role == UserRole.STUDENT
        )
        return {email: student_id for email, student_id in self._session.execute(statement)}

    def approve(self, student_ids: Collection[uuid.UUID]) -> int:
        """Approve the students that are not approved yet; returns how many changed. The time is
        the database clock; an approved student keeps its original time."""
        source = select(User.id).where(
            User.id.in_(list(student_ids)), User.role == UserRole.STUDENT
        )
        statement = (
            insert(StudentMetricsEligibility)
            .from_select(["student_id"], source)
            .on_conflict_do_nothing()
            .returning(StudentMetricsEligibility.student_id)
        )
        return len(self._session.execute(statement).all())

    def revoke(self, student_ids: Collection[uuid.UUID]) -> int:
        """Remove the approval; returns how many were approved."""
        statement = (
            delete(StudentMetricsEligibility)
            .where(StudentMetricsEligibility.student_id.in_(list(student_ids)))
            .returning(StudentMetricsEligibility.student_id)
        )
        return len(self._session.execute(statement).all())
