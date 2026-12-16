"""What to practise next for a student's own saved practice (change
`adaptive-learning-recommendations`).

Derived on reading from what `practice-assessment` stores: nothing is created, changed, logged or
sent anywhere, no model is called, and every statement carries the student.
"""

import uuid

from app.core.errors import NotFoundError
from app.models.user import User
from app.repositories.practice_attempt_repository import PracticeAttemptRepository
from app.schemas.practice_recommendations import RecommendationItem, RecommendationsResponse
from app.services.practice_progress import StoredAnswer, progress
from app.services.practice_recommendations import DocumentCoverage, recommend


class PracticeRecommendationService:
    def __init__(self, attempts: PracticeAttemptRepository) -> None:
        self._attempts = attempts

    def read(self, student: User, subject_id: uuid.UUID) -> RecommendationsResponse:
        if not self._attempts.is_enrolled(student_id=student.id, subject_id=subject_id):
            raise NotFoundError("Resource not found")
        attempts = self._attempts.total(student_id=student.id, subject_id=subject_id)
        if attempts == 0:
            return RecommendationsResponse(attempts=0, total=0, items=[])
        rows = self._attempts.latest_answers(student_id=student.id, subject_id=subject_id)
        documents = self._attempts.document_coverage(student_id=student.id, subject_id=subject_id)
        items, total = recommend(
            progress([StoredAnswer(*row) for row in rows]).topics,
            [DocumentCoverage(*row) for row in documents],
            attempts,
        )
        return RecommendationsResponse(
            attempts=attempts,
            total=total,
            items=[RecommendationItem(**vars(item)) for item in items],
        )
