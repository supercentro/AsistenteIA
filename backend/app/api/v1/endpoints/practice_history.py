"""A student's saved practice (change `practice-assessment`).

Nothing in a request chooses the student: it is the owner of the token. Saving and reading need
the three practice switches; deleting does not. Writes are committed before the response.
"""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.api.deps import (
    DbSession,
    enforce_practice_save_rate_limit,
    get_practice_assessment_service,
    require_practice_history,
    require_practice_history_save,
    require_student,
)
from app.api.document_deps import DocumentId, SubjectId
from app.api.transaction import commit_or_rollback
from app.core.errors import NotFoundError
from app.models.user import User
from app.schemas.error import ErrorResponse
from app.schemas.practice_attempt import (
    AttemptDetail,
    AttemptList,
    AttemptSaved,
    AttemptSubmission,
    ProgressResponse,
)
from app.services.practice_assessment_service import (
    PracticeAssessmentService,
    log_deleted,
    log_saved,
)

router = APIRouter(tags=["Practice"])

Service = Annotated[PracticeAssessmentService, Depends(get_practice_assessment_service)]
Reader = Annotated[User, Depends(require_practice_history)]
Owner = Annotated[User, Depends(require_student)]


def _attempt_id(request: Request) -> uuid.UUID:
    """A malformed identifier is the same `404` as an unknown one."""
    try:
        return uuid.UUID(str(request.path_params.get("attempt_id", "")))
    except ValueError:
        raise NotFoundError("Resource not found") from None


AttemptId = Annotated[uuid.UUID, Depends(_attempt_id)]


def _parameters(*names: str) -> dict[str, Any]:
    return {
        "parameters": [
            {
                "name": name,
                "in": "path",
                "required": True,
                "schema": {"type": "string", "format": "uuid"},
            }
            for name in names
        ]
    }


def _errors(extra: dict[int, str] | None = None) -> dict[int | str, dict[str, Any]]:
    described = {
        401: "Missing or invalid token",
        403: "Not a student",
        404: "Not found, not enrolled, or saved practice is off",
        500: "Unexpected error",
        503: "Database unavailable",
        **(extra or {}),
    }
    return {code: {"model": ErrorResponse, "description": d} for code, d in described.items()}


@router.post(
    "/subjects/{subject_id}/practice/{document_id}/attempts",
    response_model=AttemptSaved,
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {"model": AttemptSaved, "description": "Already saved with this attempt key"},
        **_errors(
            {
                403: "Not a student, or CONSENT_REQUIRED",
                409: "No answered question is still as it was, or the key is of another attempt",
                429: "Too many saves",
            }
        ),
    },
    summary="Save and grade a practice (enrolled student)",
    openapi_extra=_parameters("subject_id", "document_id"),
)
def save_attempt(
    student: Annotated[User, Depends(require_practice_history_save)],
    _: Annotated[None, Depends(enforce_practice_save_rate_limit)],
    subject_id: SubjectId,
    document_id: DocumentId,
    body: AttemptSubmission,
    service: Service,
    db: DbSession,
    response: Response,
) -> AttemptSaved:
    student_id = student.id  # read now: the commit expires the instance
    saved, created, evicted = service.save(student, subject_id, document_id, body)
    commit_or_rollback(db)
    # A restore repeats deletions from the log, the ones made by the limit included.
    for attempt_id in evicted:
        log_deleted(student_id, f"attempt:{attempt_id}", 1)
    if created:
        log_saved(student_id, saved.attempt.id)
    else:
        response.status_code = status.HTTP_200_OK
    return saved


@router.get(
    "/subjects/{subject_id}/practice-history",
    response_model=AttemptList,
    responses=_errors(),
    summary="List the caller's saved attempts of a subject, newest first",
    openapi_extra=_parameters("subject_id"),
)
def list_attempts(
    student: Reader,
    subject_id: SubjectId,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
    document_id: Annotated[uuid.UUID | None, Query()] = None,
) -> AttemptList:
    return service.history(student, subject_id, limit=limit, offset=offset, document_id=document_id)


@router.get(
    "/subjects/{subject_id}/practice-history/{attempt_id}",
    response_model=AttemptDetail,
    responses=_errors(),
    summary="Read one of the caller's saved attempts",
    openapi_extra=_parameters("subject_id", "attempt_id"),
)
def read_attempt(
    student: Reader, subject_id: SubjectId, attempt_id: AttemptId, service: Service
) -> AttemptDetail:
    return service.detail(student, subject_id, attempt_id)


@router.get(
    "/subjects/{subject_id}/practice-progress",
    response_model=ProgressResponse,
    responses=_errors(),
    summary="Cumulative figures of the caller's saved practice in a subject",
    openapi_extra=_parameters("subject_id"),
)
def read_progress(student: Reader, subject_id: SubjectId, service: Service) -> ProgressResponse:
    return service.progress(student, subject_id)


@router.delete(
    "/subjects/{subject_id}/practice-history/{attempt_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(),
    summary="Delete one of the caller's saved attempts",
    openapi_extra=_parameters("subject_id", "attempt_id"),
)
def delete_attempt(
    student: Owner, subject_id: SubjectId, attempt_id: AttemptId, service: Service, db: DbSession
) -> Response:
    student_id = student.id
    service.delete_one(student, subject_id, attempt_id)
    commit_or_rollback(db)
    log_deleted(student_id, f"attempt:{attempt_id}", 1)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/subjects/{subject_id}/practice-history",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(),
    summary="Delete the caller's saved attempts of a subject",
    openapi_extra=_parameters("subject_id"),
)
def delete_subject_attempts(
    student: Owner, subject_id: SubjectId, service: Service, db: DbSession
) -> Response:
    student_id = student.id
    count = service.delete_for_subject(student, subject_id)
    commit_or_rollback(db)
    log_deleted(student_id, f"subject:{subject_id}", count)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/users/me/practice-history",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(),
    summary="Delete all of the caller's saved attempts",
)
def delete_all_attempts(student: Owner, service: Service, db: DbSession) -> Response:
    student_id = student.id
    count = service.delete_all(student)
    commit_or_rollback(db)
    log_deleted(student_id, "all", count)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
