"""A student's own progress views (change `student-learning-progress`).

Read-only and derived: nothing is written, and nothing in a request chooses the student. They need
the four switches; an unknown, foreign or malformed identifier is the same `404`.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_practice_progress_service, require_learning_progress
from app.api.document_deps import DocumentId, SubjectId
from app.models.user import User
from app.schemas.error import ErrorResponse
from app.schemas.learning_progress import EvolutionResponse, OverviewResponse
from app.services.practice_progress_service import PracticeProgressService

router = APIRouter(tags=["Practice"])

Service = Annotated[PracticeProgressService, Depends(get_practice_progress_service)]
Reader = Annotated[User, Depends(require_learning_progress)]

_ERRORS = {
    401: "Missing or invalid token",
    403: "Not a student",
    404: "Not found, not enrolled, or learning progress is off",
    500: "Unexpected error",
    503: "Database unavailable",
}


def _errors() -> dict[int | str, dict[str, object]]:
    return {code: {"model": ErrorResponse, "description": d} for code, d in _ERRORS.items()}


@router.get(
    "/subjects/{subject_id}/practice-evolution/{document_id}",
    response_model=EvolutionResponse,
    responses=_errors(),
    summary="Evolution and coverage of the caller's saved practice of one document",
    openapi_extra={
        "parameters": [
            {
                "name": name,
                "in": "path",
                "required": True,
                "schema": {"type": "string", "format": "uuid"},
            }
            for name in ("subject_id", "document_id")
        ]
    },
)
def read_evolution(
    student: Reader, subject_id: SubjectId, document_id: DocumentId, service: Service
) -> EvolutionResponse:
    return service.evolution(student, subject_id, document_id)


@router.get(
    "/users/me/practice-overview",
    response_model=OverviewResponse,
    responses=_errors(),
    summary="Subjects where the caller has saved practice, most recently practised first",
)
def read_overview(
    student: Reader,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> OverviewResponse:
    return service.overview(student, limit=limit, offset=offset)
