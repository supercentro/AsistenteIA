"""Topics worth reviewing, for the teacher who owns the subject.

Change `learning-difficulty-signals`, experimental. Switched off unless `TEACHER_ACTIVITY_ENABLED`,
`TEACHER_TOPICS_ENABLED` and `TEACHER_SIGNALS_ENABLED` are all on. A student and an anonymous caller
are refused before the settings are looked at. A malformed identifier is the same `404` as an
unknown one.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.deps import get_learning_signal_service, require_teacher_signals
from app.api.document_deps import SubjectId
from app.models.user import User
from app.schemas.error import ErrorResponse
from app.schemas.signal import LearningSignalsResponse
from app.services.signal_service import LearningSignalService

router = APIRouter(prefix="/subjects/{subject_id}", tags=["Topics"])

Teacher = Annotated[User, Depends(require_teacher_signals)]
Service = Annotated[LearningSignalService, Depends(get_learning_signal_service)]


def _error(description: str) -> dict[str, Any]:
    return {"model": ErrorResponse, "description": description}


_ERRORS: dict[int | str, dict[str, Any]] = {
    401: _error("Missing or invalid token"),
    403: _error("Authenticated but not a teacher"),
    404: _error("The subject does not exist or is not yours, or the signals are off"),
    500: _error("Unexpected error"),
    503: _error("Database unavailable"),
}


@router.get(
    "/activity/signals",
    response_model=LearningSignalsResponse,
    responses=_ERRORS,
    summary="Topics worth reviewing of a subject (owner teacher, experimental)",
    openapi_extra={
        "parameters": [
            {
                "name": "subject_id",
                "in": "path",
                "required": True,
                "schema": {"type": "string", "format": "uuid"},
            }
        ]
    },
)
def get_learning_signals(
    teacher: Teacher, subject_id: SubjectId, service: Service
) -> LearningSignalsResponse:
    return service.get(teacher.id, subject_id)
