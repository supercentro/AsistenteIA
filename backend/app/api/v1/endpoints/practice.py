"""Practice questions of a subject, for its owning teacher.

Change `practice-question-bank`. Switched off unless `PRACTICE_QUESTIONS_ENABLED` is on. A student
and an anonymous caller are refused before the setting is looked at. No route here is open to a
student (theirs are in `student_practice.py`). A malformed identifier is the same `404` as an
unknown one.
"""

import logging
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import AppSettings, DbSession, require_practice_questions
from app.api.document_deps import DocumentId, SubjectId
from app.api.transaction import commit_or_rollback
from app.core.errors import NotFoundError, PracticeOutputError
from app.models.practice import QuestionState
from app.models.user import User
from app.repositories.practice_repository import PracticeRepository
from app.schemas.error import ErrorResponse
from app.schemas.practice import (
    PracticeGenerationRequest,
    PracticeGenerationResponse,
    PracticeQuestionEdit,
    PracticeQuestionList,
    PracticeQuestionView,
    PracticeRevisionBody,
)
from app.services.llm_service import build_llm_service
from app.services.llm_usage import metered, save_usage
from app.services.practice_rules import (
    ANSWER_SCHEMA,
    GeneratedQuestion,
    UnreadableOutput,
    build_practice_prompt,
    parse_questions,
    repeats_instructions,
)
from app.services.practice_service import (
    QUESTION_NOT_FOUND_MESSAGE,
    PracticeService,
    Prepared,
    Scope,
    Stored,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/subjects/{subject_id}", tags=["Practice"])

Teacher = Annotated[User, Depends(require_practice_questions)]


def _service(db: DbSession) -> PracticeService:
    return PracticeService(PracticeRepository(db))


Service = Annotated[PracticeService, Depends(_service)]


def _question_id(request: Request) -> uuid.UUID:
    try:
        return uuid.UUID(str(request.path_params.get("question_id", "")))
    except ValueError:
        raise NotFoundError(QUESTION_NOT_FOUND_MESSAGE) from None


QuestionId = Annotated[uuid.UUID, Depends(_question_id)]


def _limit_generation(request: Request, teacher: Teacher) -> None:
    """Per teacher account, not per address."""
    request.app.state.practice_rate_limiter.check(str(teacher.id))


def _error(description: str) -> dict[str, Any]:
    return {"model": ErrorResponse, "description": description}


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


_ERRORS: dict[int | str, dict[str, Any]] = {
    401: _error("Missing or invalid token"),
    403: _error("Authenticated but not a teacher"),
    404: _error("The resource does not exist or is not yours, or practice questions are off"),
    500: _error("Unexpected error"),
    503: _error("Database unavailable"),
}
_WRITE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_ERRORS,
    409: _error("details.reason: stale"),
    422: _error("Invalid body"),
}
_DOCUMENT_PATH = "/documents/{document_id}/practice-questions"
_QUESTION_PATH = "/practice-questions/{question_id}"


def _prepare_phase(
    service: PracticeService, db: Session, scope: Scope, body: PracticeGenerationRequest
) -> Prepared:
    """Authorization, limits and fragments; the session is closed so that no transaction and no
    pooled connection is held while the model answers."""
    try:
        return service.prepare(scope, count=body.count, topic_id=body.topic_id)
    finally:
        db.close()


def _store_phase(
    factory: sessionmaker[Session],
    scope: Scope,
    prepared: Prepared,
    generated: list[GeneratedQuestion],
    requested: int,
) -> Stored:
    session = factory()
    try:
        stored = PracticeService(PracticeRepository(session)).store(
            scope, prepared, generated, requested=requested
        )
        commit_or_rollback(session)
        return stored
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@router.post(
    _DOCUMENT_PATH,
    response_model=PracticeGenerationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_limit_generation)],
    responses={
        **_ERRORS,
        409: _error("details.reason: not_ready, no_material or limit_reached"),
        422: _error("Invalid body"),
        429: _error("Too many generation requests"),
        502: _error("The model failed, refused or gave nothing usable"),
    },
    summary="Generate draft questions from one document (owner teacher)",
    openapi_extra=_parameters("subject_id", "document_id"),
)
async def generate_questions(
    request: Request,
    body: PracticeGenerationRequest,
    teacher: Teacher,
    subject_id: SubjectId,
    document_id: DocumentId,
    service: Service,
    db: DbSession,
    settings: AppSettings,
) -> PracticeGenerationResponse:
    scope = Scope(teacher.id, subject_id, document_id)
    prepared = await run_in_threadpool(_prepare_phase, service, db, scope, body)
    system, messages = build_practice_prompt(
        [f.content for f in prepared.fragments], count=body.count
    )
    llm = build_llm_service(settings)
    sessions = request.app.state.session_factory
    if settings.llm_usage_metering_enabled:
        output = await metered(
            lambda: llm.generate(system, messages, response_schema=ANSWER_SCHEMA),
            llm=llm,
            sink=lambda item: save_usage(sessions, item),
            model=settings.chat_llm_model,
            backend=settings.llm_backend,
            purpose="practice",
        )
    else:
        output = await llm.generate(system, messages, response_schema=ANSWER_SCHEMA)
    if repeats_instructions(output):
        # Not trusted in part: an answer that obeyed the material is refused as a whole.
        logger.warning("practice answer repeats the instructions document=%s", scope.document_id)
        raise PracticeOutputError()
    try:
        generated, discarded = parse_questions(output, fragments=len(prepared.fragments))
    except UnreadableOutput:
        raise PracticeOutputError() from None
    if not generated:
        raise PracticeOutputError()
    stored = await run_in_threadpool(_store_phase, sessions, scope, prepared, generated, body.count)
    return PracticeGenerationResponse(
        items=stored.views, discarded=discarded + stored.over, duplicates=stored.duplicates
    )


@router.get(
    _DOCUMENT_PATH,
    response_model=PracticeQuestionList,
    responses=_ERRORS,
    summary="Questions of one document (owner teacher)",
    openapi_extra=_parameters("subject_id", "document_id"),
)
def list_questions(
    teacher: Teacher, subject_id: SubjectId, document_id: DocumentId, service: Service
) -> PracticeQuestionList:
    scope = Scope(teacher.id, subject_id, document_id)
    return service.for_document(scope)


@router.put(
    _QUESTION_PATH,
    response_model=PracticeQuestionView,
    responses=_WRITE_ERRORS,
    summary="Edit a question; it returns to draft (owner teacher)",
    openapi_extra=_parameters("subject_id", "question_id"),
)
def edit_question(
    body: PracticeQuestionEdit,
    teacher: Teacher,
    subject_id: SubjectId,
    question_id: QuestionId,
    service: Service,
    db: DbSession,
) -> PracticeQuestionView:
    view = service.edit(teacher.id, subject_id, question_id, body)
    commit_or_rollback(db)
    return view


@router.post(
    _QUESTION_PATH + "/publish",
    response_model=PracticeQuestionView,
    responses=_WRITE_ERRORS,
    summary="Publish a reviewed question (owner teacher)",
    openapi_extra=_parameters("subject_id", "question_id"),
)
def publish_question(
    body: PracticeRevisionBody,
    teacher: Teacher,
    subject_id: SubjectId,
    question_id: QuestionId,
    service: Service,
    db: DbSession,
) -> PracticeQuestionView:
    view = service.set_state(
        teacher.id, subject_id, question_id, body.revision, QuestionState.PUBLISHED
    )
    commit_or_rollback(db)
    return view


@router.post(
    _QUESTION_PATH + "/unpublish",
    response_model=PracticeQuestionView,
    responses=_WRITE_ERRORS,
    summary="Return a question to draft (owner teacher)",
    openapi_extra=_parameters("subject_id", "question_id"),
)
def unpublish_question(
    body: PracticeRevisionBody,
    teacher: Teacher,
    subject_id: SubjectId,
    question_id: QuestionId,
    service: Service,
    db: DbSession,
) -> PracticeQuestionView:
    view = service.set_state(
        teacher.id, subject_id, question_id, body.revision, QuestionState.DRAFT
    )
    commit_or_rollback(db)
    return view


@router.delete(
    _QUESTION_PATH,
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=_WRITE_ERRORS,
    summary="Delete a question (owner teacher)",
    openapi_extra=_parameters("subject_id", "question_id"),
)
def delete_question(
    teacher: Teacher,
    subject_id: SubjectId,
    question_id: QuestionId,
    service: Service,
    db: DbSession,
    revision: Annotated[int, Query(ge=1, le=2_000_000_000)],
) -> Response:
    service.delete(teacher.id, subject_id, question_id, revision)
    commit_or_rollback(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
