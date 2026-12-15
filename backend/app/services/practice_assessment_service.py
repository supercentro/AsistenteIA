"""Saving, reading and deleting a student's own practice (change `practice-assessment`).

Saving takes the locks of the chat and of the preferences (student and subject, then the user row),
so a withdrawal, an unenrolment or an account deletion cannot interleave. The answers are graded
here from the stored questions; nothing the browser says about a result is used. The caller commits
before it answers and logs afterwards, with identifiers and counts of attempts only.
"""

import logging
import uuid

from psycopg import errors as pg_errors
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.errors import (
    ConsentRequiredError,
    NotFoundError,
    PracticeConflictError,
    UnauthorizedError,
)
from app.core.security import TOKEN_ERROR_MESSAGE
from app.models.practice_attempt import MAX_ATTEMPTS_PER_DOCUMENT
from app.models.user import User
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.practice_attempt_repository import (
    NewAnswer,
    PracticeAttemptRepository,
    StoredAttempt,
)
from app.repositories.user_repository import UserRepository
from app.schemas.practice import PracticeQuestionTopic
from app.schemas.practice_attempt import (
    AttemptAnswer,
    AttemptDetail,
    AttemptList,
    AttemptQuestion,
    AttemptSaved,
    AttemptSubmission,
    AttemptSummary,
    CumulativeFigures,
    CumulativeTopic,
    ProgressResponse,
)
from app.services.consent_service import has_current_consent
from app.services.practice_progress import StoredAnswer, percent, progress

logger = logging.getLogger(__name__)


def _not_found() -> NotFoundError:
    return NotFoundError("Resource not found")


def _summary(attempt: StoredAttempt) -> AttemptSummary:
    return AttemptSummary(
        id=attempt.id,
        document_id=attempt.document_id,
        filename=attempt.filename,
        created_at=attempt.created_at,
        answered=attempt.answered,
        correct=attempt.correct,
        percent=percent(attempt.correct, attempt.answered),
    )


class PracticeAssessmentService:
    def __init__(
        self,
        attempts: PracticeAttemptRepository,
        enrollments: EnrollmentRepository,
        users: UserRepository,
        settings: Settings,
    ) -> None:
        self._attempts = attempts
        self._enrollments = enrollments
        self._users = users
        self._settings = settings

    def save(
        self,
        student: User,
        subject_id: uuid.UUID,
        document_id: uuid.UUID,
        submission: AttemptSubmission,
    ) -> tuple[AttemptSaved, bool, list[uuid.UUID]]:
        """The saved attempt, whether this call stored it, and the ones the limit removed."""
        self._enrollments.lock_student_subject(student.id, subject_id)
        locked = self._users.lock_for_consent_read(student.id)
        if locked is None:
            raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers={"WWW-Authenticate": "Bearer"})
        if not has_current_consent(locked, self._settings):
            raise ConsentRequiredError()
        self._require_enrolled(student.id, subject_id)

        existing = self._attempts.id_of_key(
            student_id=student.id, attempt_key=submission.attempt_key
        )
        if existing is not None:
            stored = self._one(student.id, subject_id, existing)
            if stored is None or stored.document_id != document_id:
                raise PracticeConflictError("attempt_key_reused")
            replayed = AttemptSaved(
                attempt=_summary(stored),
                skipped=max(len(submission.answers) - stored.answered, 0),
                removed_oldest=False,
            )
            return replayed, False, []

        if not self._attempts.has_document(subject_id=subject_id, document_id=document_id):
            raise _not_found()
        answers = self._grade(subject_id, document_id, submission)
        if not answers:
            raise PracticeConflictError("questions_changed")
        removed = self._attempts.delete_oldest_beyond(
            student_id=student.id, document_id=document_id, keep=MAX_ATTEMPTS_PER_DOCUMENT - 1
        )
        try:
            attempt_id = self._attempts.add(
                student_id=student.id,
                subject_id=subject_id,
                document_id=document_id,
                attempt_key=submission.attempt_key,
                policy_version=self._settings.privacy_policy_version,
                answers=answers,
            )
        except IntegrityError as error:
            if isinstance(error.orig, pg_errors.ForeignKeyViolation):
                raise _not_found() from None  # the document was deleted meanwhile
            if isinstance(error.orig, pg_errors.UniqueViolation):
                raise PracticeConflictError("attempt_key_reused") from None
            raise
        saved = self._one(student.id, subject_id, attempt_id)
        if saved is None:
            raise _not_found()
        result = AttemptSaved(
            attempt=_summary(saved),
            skipped=len(submission.answers) - len(answers),
            removed_oldest=bool(removed),
        )
        return result, True, removed

    def _grade(
        self, subject_id: uuid.UUID, document_id: uuid.UUID, submission: AttemptSubmission
    ) -> list[NewAnswer]:
        """The answers that count: published questions of the document, at the answered revision."""
        questions = self._attempts.published_questions(
            subject_id=subject_id, question_ids=[a.question_id for a in submission.answers]
        )
        graded = []
        for answer in submission.answers:
            question = questions.get(answer.question_id)
            if (
                question is None
                or question.document_id != document_id
                or question.revision != answer.revision
            ):
                continue
            graded.append(
                NewAnswer(
                    question_id=question.id,
                    question_revision=question.revision,
                    selected_option=answer.selected_option,
                    is_correct=answer.selected_option == question.correct_option,
                    topic_title=question.topic_title,
                    topic_start_page=question.topic_start_page,
                    topic_end_page=question.topic_end_page,
                )
            )
        return graded

    def history(
        self,
        student: User,
        subject_id: uuid.UUID,
        *,
        limit: int,
        offset: int,
        document_id: uuid.UUID | None = None,
    ) -> AttemptList:
        self._require_enrolled(student.id, subject_id)
        rows = self._attempts.attempts(
            student_id=student.id,
            subject_id=subject_id,
            document_id=document_id,
            limit=limit,
            offset=offset,
        )
        return AttemptList(
            items=[_summary(row) for row in rows],
            total=self._attempts.total(
                student_id=student.id, subject_id=subject_id, document_id=document_id
            ),
        )

    def detail(self, student: User, subject_id: uuid.UUID, attempt_id: uuid.UUID) -> AttemptDetail:
        self._require_enrolled(student.id, subject_id)
        stored = self._one(student.id, subject_id, attempt_id)
        if stored is None:
            raise _not_found()
        answers = self._attempts.answers(student_id=student.id, attempt_id=attempt_id)
        questions = self._attempts.published_questions(
            subject_id=subject_id, question_ids=[a.question_id for a in answers]
        )
        items = []
        for answer in answers:
            question = questions.get(answer.question_id)
            shown = None
            if question is not None and question.revision == answer.question_revision:
                shown = AttemptQuestion(
                    text=question.text,
                    options=list(question.options),
                    correct_option=question.correct_option,
                    explanation=question.explanation,
                )
            topic = None
            if (
                answer.topic_title is not None
                and answer.topic_start_page is not None
                and answer.topic_end_page is not None
            ):
                topic = PracticeQuestionTopic(
                    title=answer.topic_title,
                    start_page=answer.topic_start_page,
                    end_page=answer.topic_end_page,
                )
            items.append(
                AttemptAnswer(
                    question_id=answer.question_id,
                    revision=answer.question_revision,
                    selected_option=answer.selected_option,
                    is_correct=answer.is_correct,
                    topic=topic,
                    question=shown,
                )
            )
        return AttemptDetail(**_summary(stored).model_dump(), answers=items)

    def progress(self, student: User, subject_id: uuid.UUID) -> ProgressResponse:
        self._require_enrolled(student.id, subject_id)
        rows = self._attempts.answer_history(student_id=student.id, subject_id=subject_id)
        figures = progress([StoredAnswer(*row) for row in rows])
        return ProgressResponse(
            attempts=self._attempts.total(student_id=student.id, subject_id=subject_id),
            subject=CumulativeFigures(
                answered=figures.answered, correct=figures.correct, percent=figures.percent
            ),
            topics=[CumulativeTopic(**vars(topic)) for topic in figures.topics],
        )

    # Deleting needs neither enrolment, consent nor the switches: what was stored can always go.
    def delete_one(self, student: User, subject_id: uuid.UUID, attempt_id: uuid.UUID) -> None:
        if not self._attempts.delete_one(
            student_id=student.id, subject_id=subject_id, attempt_id=attempt_id
        ):
            raise _not_found()

    def delete_for_subject(self, student: User, subject_id: uuid.UUID) -> int:
        return self._attempts.delete_for_subject(student_id=student.id, subject_id=subject_id)

    def delete_all(self, student: User) -> int:
        return self._attempts.delete_all(student_id=student.id)

    def _one(
        self, student_id: uuid.UUID, subject_id: uuid.UUID, attempt_id: uuid.UUID
    ) -> StoredAttempt | None:
        rows = self._attempts.attempts(
            student_id=student_id, subject_id=subject_id, attempt_id=attempt_id
        )
        return rows[0] if rows else None

    def _require_enrolled(self, student_id: uuid.UUID, subject_id: uuid.UUID) -> None:
        if not self._attempts.is_enrolled(student_id=student_id, subject_id=subject_id):
            raise _not_found()


def log_saved(student_id: uuid.UUID, attempt_id: uuid.UUID) -> None:
    logger.info("practice attempt saved student=%s attempt=%s", student_id, attempt_id)


def log_deleted(student_id: uuid.UUID, target: str, count: int) -> None:
    """Written after the commit: a restore repeats deletions from these lines."""
    logger.info(
        "practice attempts deleted student=%s target=%s count=%d", student_id, target, count
    )
