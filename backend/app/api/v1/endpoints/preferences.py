"""Explanation preferences of a student in a subject (change `student-learning-profile`).

Nothing in a request chooses the student: it is the owner of the token. Writes are committed before
the response is built (a refused commit is an error, never a 200) and logged only afterwards, with
identifiers and never a choice.
"""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import (
    DbSession,
    get_preference_service,
    require_student,
    require_student_preferences,
)
from app.api.transaction import commit_or_rollback
from app.models.user import User
from app.schemas.error import ErrorResponse
from app.schemas.preference import PreferencesResponse, PreferencesUpdate
from app.services.preference_service import PreferenceService

router = APIRouter(prefix="/subjects/{subject_id}/preferences", tags=["Preferences"])


def _error(description: str) -> dict[str, Any]:
    return {"model": ErrorResponse, "description": description}


_READ_ERRORS: dict[int | str, dict[str, Any]] = {
    401: _error("Missing or invalid token"),
    403: _error("Authenticated but not a student"),
    404: _error("Not enrolled, unknown subject, or the capability is off"),
    500: _error("Unexpected error"),
    503: _error("Database unavailable"),
}
_WRITE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_READ_ERRORS,
    403: _error("Not a student, or the consent of the current policy version is missing"),
}
_DELETE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_READ_ERRORS,
    404: _error("Not enrolled or unknown subject"),
}


@router.get("", response_model=PreferencesResponse, responses=_READ_ERRORS)
def read_preferences(
    subject_id: uuid.UUID,
    student: Annotated[User, Depends(require_student_preferences)],
    service: Annotated[PreferenceService, Depends(get_preference_service)],
) -> PreferencesResponse:
    return service.read(student, subject_id)


@router.put("", response_model=PreferencesResponse, responses=_WRITE_ERRORS)
def replace_preferences(
    subject_id: uuid.UUID,
    body: PreferencesUpdate,
    student: Annotated[User, Depends(require_student_preferences)],
    service: Annotated[PreferenceService, Depends(get_preference_service)],
    db: DbSession,
) -> PreferencesResponse:
    """Replace both choices of the caller in an enrolled subject (a missing key is null)."""
    student_id = student.id  # read now: the commit expires the instance
    result = service.save(student, subject_id, body)
    commit_or_rollback(db)
    service.log_replaced(student_id, subject_id)
    return result


@router.delete("", status_code=status.HTTP_204_NO_CONTENT, responses=_DELETE_ERRORS)
def delete_preferences(
    subject_id: uuid.UUID,
    student: Annotated[User, Depends(require_student)],
    service: Annotated[PreferenceService, Depends(get_preference_service)],
    db: DbSession,
) -> Response:
    """Delete the caller's choices of an enrolled subject; 204 also when none is stored."""
    student_id = student.id
    service.delete_for_subject(student, subject_id)
    commit_or_rollback(db)
    service.log_deleted(student_id, subject_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
