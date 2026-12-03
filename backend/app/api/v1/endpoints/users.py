from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.deps import (
    CurrentUser,
    DbSession,
    enforce_account_delete_rate_limit,
    get_account_service,
    get_consent_service,
    get_preference_service,
    require_student,
)
from app.api.transaction import commit_or_rollback
from app.models.user import User
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.account import AccountDeleteRequest
from app.schemas.consent import ConsentRequest
from app.schemas.error import ErrorResponse
from app.schemas.user import UserResponse
from app.services.account_service import AccountService
from app.services.consent_service import ConsentService
from app.services.preference_service import PreferenceService

router = APIRouter(prefix="/users", tags=["Auth"])


@router.get("/me", response_model=UserResponse)
def read_me(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user)


@router.post("/me/consent", response_model=UserResponse)
def record_consent(
    body: ConsentRequest,
    user: CurrentUser,
    service: Annotated[ConsentService, Depends(get_consent_service)],
    db: DbSession,
) -> UserResponse:
    """Record acceptance of the current privacy-policy version (updates version and date).

    The evidence is committed here, before the response is built: a database refusal (for example a
    missing privilege) becomes an error response and never a 200 without stored evidence.
    """
    updated = service.record(user, body.consent_version)
    commit_or_rollback(db)
    service.log_acceptance(updated)
    return UserResponse.model_validate(updated)


@router.delete("/me/consent", response_model=UserResponse)
def withdraw_consent(
    user: CurrentUser,
    service: Annotated[ConsentService, Depends(get_consent_service)],
    db: DbSession,
) -> UserResponse:
    """Withdraw the caller's consent. Deletes nothing; the chat is refused until a new acceptance.

    Only the token says whose consent it is. Committed before the response is built, and logged only
    once the database has accepted it.
    """
    updated, changed = service.withdraw(user)
    commit_or_rollback(db)
    if changed:
        service.log_withdrawal(updated)
    return UserResponse.model_validate(updated)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    body: AccountDeleteRequest,
    user: CurrentUser,
    request: Request,
    service: Annotated[AccountService, Depends(get_account_service)],
    db: DbSession,
) -> Response:
    """Delete the caller's account and everything that depends on it (right to erasure).

    Nothing in the request chooses the account: it is the token's owner. The attempt is counted
    here, after the body was validated, so a malformed request does not use one. Committed before
    the response; logged only once the database has accepted it.
    """
    account_id = user.id  # read now: the instance is expired by the commit and its row is gone
    enforce_account_delete_rate_limit(request, user)
    service.delete(user, body.password)
    commit_or_rollback(db)
    service.log_deletion(account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/me/conversations", status_code=status.HTTP_204_NO_CONTENT)
def delete_all_conversations(
    student: Annotated[User, Depends(require_student)],
    db: DbSession,
) -> Response:
    """Delete all of the current student's conversations (right to erasure)."""
    repo = ConversationRepository(db)
    repo.delete_all_by_student(student.id)
    commit_or_rollback(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/me/preferences",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid token"},
        403: {"model": ErrorResponse, "description": "Authenticated but not a student"},
        500: {"model": ErrorResponse, "description": "Unexpected error"},
        503: {"model": ErrorResponse, "description": "Database unavailable"},
    },
)
def delete_all_preferences(
    student: Annotated[User, Depends(require_student)],
    service: Annotated[PreferenceService, Depends(get_preference_service)],
    db: DbSession,
) -> Response:
    """Delete the caller's explanation preferences of every subject (right to erasure).

    Available whatever the state of the consent and of the capability switch, and also for a
    subject the student is no longer enrolled in.
    """
    student_id = student.id
    service.delete_all(student)
    commit_or_rollback(db)
    service.log_deleted(student_id, None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
