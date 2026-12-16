"""What to practise next, for the caller's own saved practice (change
`adaptive-learning-recommendations`).

Read-only and derived: nothing is written, and nothing in a request chooses the student. It needs
the five switches; an unknown, foreign or malformed identifier is the same `404`.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_practice_recommendation_service, require_adaptive_recommendations
from app.api.document_deps import SubjectId
from app.models.user import User
from app.schemas.error import ErrorResponse
from app.schemas.practice_recommendations import RecommendationsResponse
from app.services.practice_recommendation_service import PracticeRecommendationService

router = APIRouter(tags=["Practice"])

Service = Annotated[PracticeRecommendationService, Depends(get_practice_recommendation_service)]
Reader = Annotated[User, Depends(require_adaptive_recommendations)]

_ERRORS = {
    401: "Missing or invalid token",
    403: "Not a student",
    404: "Not found, not enrolled, or the recommendations are off",
    500: "Unexpected error",
    503: "Database unavailable",
}


@router.get(
    "/subjects/{subject_id}/practice-recommendations",
    response_model=RecommendationsResponse,
    responses={
        code: {"model": ErrorResponse, "description": text} for code, text in _ERRORS.items()
    },
    summary="What the caller could practise next in a subject, by fixed rules",
)
def read_recommendations(
    student: Reader, subject_id: SubjectId, service: Service
) -> RecommendationsResponse:
    return service.read(student, subject_id)
