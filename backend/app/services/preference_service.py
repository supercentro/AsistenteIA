"""Explanation preferences of a student: read, replace, delete (change `student-learning-profile`).

The order of the locks is the one of the chat store step and of the removal of an enrolment, so the
operations cannot deadlock: the advisory lock of the student and the subject first, then the shared
lock of the user row, then the checks, then the write (design P13). The caller commits before it
answers and logs afterwards.
"""

import logging
import uuid

from psycopg import errors as pg_errors
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.errors import ConsentRequiredError, NotFoundError, UnauthorizedError
from app.core.security import TOKEN_ERROR_MESSAGE
from app.models.user import User
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.preference_repository import PreferenceRepository, StoredPreference
from app.repositories.user_repository import UserRepository
from app.schemas.preference import PreferencesResponse, PreferencesUpdate
from app.services.consent_service import has_current_consent

logger = logging.getLogger(__name__)


def _not_found() -> NotFoundError:
    return NotFoundError("Resource not found")


class PreferenceService:
    def __init__(
        self,
        preferences: PreferenceRepository,
        enrollments: EnrollmentRepository,
        users: UserRepository,
        settings: Settings,
    ) -> None:
        self._preferences = preferences
        self._enrollments = enrollments
        self._users = users
        self._settings = settings

    def read(self, student: User, subject_id: uuid.UUID) -> PreferencesResponse:
        self._require_enrolled(student.id, subject_id)
        stored = self._preferences.get_stored(student_id=student.id, subject_id=subject_id)
        return self._view(subject_id, stored)

    def save(
        self, student: User, subject_id: uuid.UUID, update: PreferencesUpdate
    ) -> PreferencesResponse:
        """Replace both choices; both empty leave no row. Consent comes before the enrolment."""
        self._enrollments.lock_student_subject(student.id, subject_id)
        locked = self._users.lock_for_consent_read(student.id)
        if locked is None:
            raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers={"WWW-Authenticate": "Bearer"})
        if not has_current_consent(locked, self._settings):
            raise ConsentRequiredError()
        self._require_enrolled(student.id, subject_id)
        if update.answer_length is None and update.explanation_style is None:
            self._preferences.delete_for_student_subject(
                student_id=student.id, subject_id=subject_id
            )
            return self._view(subject_id, None)
        try:
            stored = self._preferences.upsert_choices(
                student_id=student.id,
                subject_id=subject_id,
                answer_length=update.answer_length,
                explanation_style=update.explanation_style,
            )
        except IntegrityError as error:
            if not isinstance(error.orig, pg_errors.ForeignKeyViolation):
                raise
            # The subject was deleted between the check and the write (the account cannot be: the
            # shared lock of its row is held).
            raise _not_found() from None
        return self._view(subject_id, stored)

    def delete_for_subject(self, student: User, subject_id: uuid.UUID) -> None:
        self._require_enrolled(student.id, subject_id)
        self._preferences.delete_for_student_subject(student_id=student.id, subject_id=subject_id)

    def delete_all(self, student: User) -> None:
        self._preferences.delete_all_for_student(student.id)

    @staticmethod
    def log_replaced(student_id: uuid.UUID, subject_id: uuid.UUID) -> None:
        logger.info("preferences replaced student=%s subject=%s", student_id, subject_id)

    @staticmethod
    def log_deleted(student_id: uuid.UUID, subject_id: uuid.UUID | None) -> None:
        logger.info("preferences deleted student=%s subject=%s", student_id, subject_id or "all")

    def _require_enrolled(self, student_id: uuid.UUID, subject_id: uuid.UUID) -> None:
        if self._enrollments.is_enrolled(student_id=student_id, subject_id=subject_id):
            return
        if not self._users.is_registered(student_id):
            raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers={"WWW-Authenticate": "Bearer"})
        # Not enrolled and an unknown subject get the same answer: a preferences route has no
        # reason to reveal that a subject exists.
        raise _not_found()

    @staticmethod
    def _view(subject_id: uuid.UUID, stored: StoredPreference | None) -> PreferencesResponse:
        if stored is None:
            return PreferencesResponse(
                subject_id=subject_id, answer_length=None, explanation_style=None, updated_at=None
            )
        return PreferencesResponse.model_validate(
            {
                "subject_id": subject_id,
                "answer_length": stored.answer_length,
                "explanation_style": stored.explanation_style,
                "updated_at": stored.updated_at,
            }
        )
