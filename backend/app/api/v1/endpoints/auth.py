from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import (
    CurrentUser,
    DbSession,
    enforce_login_rate_limit,
    enforce_register_rate_limit,
    get_auth_service,
)
from app.api.transaction import commit_or_rollback
from app.core.errors import InvalidCredentialsError
from app.schemas.auth import (
    LoginRequest,
    MfaChallengeResponse,
    MfaVerifyRequest,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.services.auth_service import INVALID_CREDENTIALS_MESSAGE, AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])

AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_register_rate_limit)],
)
def register(body: RegisterRequest, service: AuthServiceDep, db: DbSession) -> UserResponse:
    """Public registration: always creates a student; stored before the 201 is built."""
    user = service.register_student(body.name, body.email, body.password)
    commit_or_rollback(db)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse | MfaChallengeResponse,
    dependencies=[Depends(enforce_login_rate_limit)],
)
def login(body: LoginRequest, service: AuthServiceDep) -> TokenResponse | MfaChallengeResponse:
    """Teachers and students get the token; an administrator gets a challenge to complete."""
    return service.login(body.email, body.password)


@router.post(
    "/mfa/verify",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_login_rate_limit)],
)
def verify_mfa(body: MfaVerifyRequest, service: AuthServiceDep, db: DbSession) -> TokenResponse:
    """Second step for administrators. A refusal is committed first (it may have counted a failure
    or locked the account) and then answered with the same 401 as a failed login."""
    token = service.verify_mfa(body.challenge, body.code)
    commit_or_rollback(db)
    if token is None:
        raise InvalidCredentialsError(INVALID_CREDENTIALS_MESSAGE)
    return token


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: CurrentUser, service: AuthServiceDep, db: DbSession) -> Response:
    """Revoke every token of the caller, any role. Committed before the 204 is sent."""
    service.logout(user)
    commit_or_rollback(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
