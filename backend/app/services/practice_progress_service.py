"""Progress views of a student's own saved practice (change `student-learning-progress`).

Everything is derived on reading from what `practice-assessment` stores: nothing is created,
changed or logged here, and every statement carries the student.
"""

import uuid

from app.core.errors import NotFoundError
from app.models.user import User
from app.repositories.practice_attempt_repository import PracticeAttemptRepository
from app.schemas.learning_progress import (
    Coverage,
    EvolutionPoint,
    EvolutionResponse,
    OverviewItem,
    OverviewResponse,
)
from app.services.practice_evolution import EvolutionAnswer, change_in_points, evolution
from app.services.practice_progress import percent


def _not_found() -> NotFoundError:
    return NotFoundError("Resource not found")


class PracticeProgressService:
    def __init__(self, attempts: PracticeAttemptRepository) -> None:
        self._attempts = attempts

    def evolution(
        self, student: User, subject_id: uuid.UUID, document_id: uuid.UUID
    ) -> EvolutionResponse:
        if not self._attempts.is_enrolled(student_id=student.id, subject_id=subject_id):
            raise _not_found()
        filename = self._attempts.document_filename(subject_id=subject_id, document_id=document_id)
        if filename is None:
            raise _not_found()
        rows = self._attempts.evolution_answers(
            student_id=student.id, subject_id=subject_id, document_id=document_id
        )
        points = evolution([EvolutionAnswer(*row) for row in rows])
        answered, published = self._attempts.coverage(
            student_id=student.id, subject_id=subject_id, document_id=document_id
        )
        return EvolutionResponse(
            document_id=document_id,
            filename=filename,
            points=[EvolutionPoint(**vars(point)) for point in points],
            change_points=change_in_points(points),
            coverage=Coverage(answered=answered, published=published),
        )

    def overview(self, student: User, *, limit: int, offset: int) -> OverviewResponse:
        subjects = self._attempts.overview_subjects(
            student_id=student.id, limit=limit, offset=offset
        )
        results = (
            self._attempts.latest_results_by_subject(
                student_id=student.id, subject_ids=[row.subject_id for row in subjects]
            )
            if subjects
            else {}
        )
        items = []
        for row in subjects:
            answered, correct = results.get(row.subject_id, (0, 0))
            items.append(
                OverviewItem(
                    subject_id=row.subject_id,
                    subject_name=row.name,
                    attempts=row.attempts,
                    last_practised_at=row.last_practised_at,
                    answered=answered,
                    correct=correct,
                    percent=percent(correct, answered) if answered else 0,
                )
            )
        return OverviewResponse(
            items=items, total=self._attempts.overview_total(student_id=student.id)
        )
