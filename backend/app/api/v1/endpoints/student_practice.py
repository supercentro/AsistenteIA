"""Published practice questions of a subject, for its enrolled students.

Change `student-practice-questions`. Two reads, no model call and no route that receives an answer.
Off unless `PRACTICE_QUESTIONS_ENABLED` and `STUDENT_PRACTICE_ENABLED` are both on. A malformed
identifier is the same `404` as an unknown one.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.deps import DbSession, require_student_practice
from app.api.document_deps import DocumentId, SubjectId
from app.models.user import User
from app.repositories.student_practice_repository import StudentPracticeRepository
from app.schemas.error import ErrorResponse
from app.schemas.practice import StudentPracticeDocumentList, StudentPracticeQuestionList
from app.services.student_practice_service import StudentPracticeService

router = APIRouter(prefix="/subjects/{subject_id}/practice", tags=["Practice"])

Student = Annotated[User, Depends(require_student_practice)]


def _service(db: DbSession) -> StudentPracticeService:
    return StudentPracticeService(StudentPracticeRepository(db))


Service = Annotated[StudentPracticeService, Depends(_service)]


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


def _error(description: str) -> dict[str, Any]:
    return {"model": ErrorResponse, "description": description}


_ERRORS: dict[int | str, dict[str, Any]] = {
    401: _error("Missing or invalid token"),
    403: _error("Not a student, or CONSENT_REQUIRED: no current privacy-policy consent"),
    404: _error("Not found, not enrolled, nothing published, or student practice is off"),
    500: _error("Unexpected error"),
    503: _error("Database unavailable"),
}


@router.get(
    "",
    response_model=StudentPracticeDocumentList,
    responses=_ERRORS,
    summary="List the documents with published questions (enrolled student)",
    openapi_extra=_parameters("subject_id"),
)
def list_practice_documents(
    student: Student, subject_id: SubjectId, service: Service
) -> StudentPracticeDocumentList:
    return service.documents(student_id=student.id, subject_id=subject_id)


@router.get(
    "/{document_id}",
    response_model=StudentPracticeQuestionList,
    responses=_ERRORS,
    summary="Read the published questions of one document (enrolled student)",
    openapi_extra=_parameters("subject_id", "document_id"),
)
def read_practice_questions(
    student: Student, subject_id: SubjectId, document_id: DocumentId, service: Service
) -> StudentPracticeQuestionList:
    return service.questions(student_id=student.id, subject_id=subject_id, document_id=document_id)
