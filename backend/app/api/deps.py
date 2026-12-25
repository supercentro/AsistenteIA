"""Shared FastAPI dependencies."""

import logging
from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.errors import (
    ConsentRequiredError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from app.core.llm_prices import parse_prices
from app.core.rate_limit import RateLimiter
from app.core.security import TOKEN_ERROR_MESSAGE, PasswordService, decode_access_claims
from app.models.user import User, UserRole
from app.rag.embedder import Embedder
from app.repositories.activity_repository import ActivityRepository
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.llm_usage_repository import LLMUsageRepository
from app.repositories.practice_attempt_repository import PracticeAttemptRepository
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.rag_quality_repository import RagQualityRepository
from app.repositories.signal_repository import SignalRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.topic_repository import TopicRepository
from app.repositories.user_repository import UserRepository
from app.services.account_service import AccountService
from app.services.activity_service import ActivityService
from app.services.auth_service import AuthService
from app.services.consent_service import ConsentService, has_current_consent
from app.services.enrollment_service import EnrollmentService
from app.services.llm_usage_dashboard import UsageDashboardService
from app.services.practice_assessment_service import PracticeAssessmentService
from app.services.practice_progress_service import PracticeProgressService
from app.services.practice_recommendation_service import PracticeRecommendationService
from app.services.preference_service import PreferenceService
from app.services.rag_quality_service import RagQualityService
from app.services.signal_service import LearningSignalService
from app.services.subject_service import SubjectService
from app.services.topic_ranking_service import TopicRankingService
from app.services.topic_service import DocumentTopicService

logger = logging.getLogger(__name__)

# auto_error=False: missing or malformed headers produce our own 401 Error body.
bearer_scheme = HTTPBearer(auto_error=False)


def get_db(request: Request) -> Iterator[Session]:
    """One transaction per request: commit on success, roll back on any error."""
    factory: sessionmaker[Session] = request.app.state.session_factory
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


DbSession = Annotated[Session, Depends(get_db)]


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


AppSettings = Annotated[Settings, Depends(get_settings)]


def get_embedder(request: Request) -> Embedder:
    embedder: Embedder = request.app.state.embedder
    return embedder


AppEmbedder = Annotated[Embedder, Depends(get_embedder)]


def get_user_repository(db: DbSession) -> UserRepository:
    return UserRepository(db)


def get_subject_repository(db: DbSession) -> SubjectRepository:
    return SubjectRepository(db)


def get_subject_service(
    subjects: Annotated[SubjectRepository, Depends(get_subject_repository)],
) -> SubjectService:
    return SubjectService(subjects)


def get_enrollment_service(
    db: DbSession,
    subjects: Annotated[SubjectRepository, Depends(get_subject_repository)],
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> EnrollmentService:
    return EnrollmentService(subjects, EnrollmentRepository(db), users)


def get_auth_service(
    request: Request, users: Annotated[UserRepository, Depends(get_user_repository)]
) -> AuthService:
    passwords: PasswordService = request.app.state.password_service
    return AuthService(users, passwords, request.app.state.settings)


def get_consent_service(
    settings: AppSettings,
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> ConsentService:
    return ConsentService(settings, users)


def get_account_service(
    request: Request,
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> AccountService:
    passwords: PasswordService = request.app.state.password_service
    return AccountService(users, passwords)


def _client_key(request: Request) -> str:
    """Connection peer address; forwarding headers are never consulted."""
    return request.client.host if request.client else "unknown"


def enforce_login_rate_limit(request: Request) -> None:
    limiter: RateLimiter = request.app.state.login_rate_limiter
    limiter.check(_client_key(request))


def enforce_register_rate_limit(request: Request) -> None:
    limiter: RateLimiter = request.app.state.register_rate_limiter
    limiter.check(_client_key(request))


def enforce_chat_rate_limit(request: Request) -> None:
    limiter: RateLimiter = request.app.state.chat_rate_limiter
    limiter.check(_client_key(request))


def enforce_account_delete_rate_limit(request: Request, user: User) -> None:
    """Per authenticated account, never per address: users behind one proxy share an address."""
    limiter: RateLimiter = request.app.state.account_delete_rate_limiter
    limiter.check(str(user.id))


def authenticate(
    credentials: HTTPAuthorizationCredentials | None, settings: Settings, users: UserRepository
) -> User:
    """Authenticate the Bearer token; the user, and therefore the role, comes from the database."""
    challenge = {"WWW-Authenticate": "Bearer"}
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers=challenge)
    try:
        claims = decode_access_claims(credentials.credentials, settings)
    except UnauthorizedError:
        logger.info("token rejected")
        raise
    user = users.get_by_id(claims.user_id)
    if user is None:
        logger.info("token rejected: unknown user id=%s", claims.user_id)
        raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers=challenge)
    # Revocation and disabling (change `admin-security`): the row is already loaded, so this costs
    # no query. Same generic error as any invalid token; the log names only the account.
    if user.disabled_at is not None or claims.token_version != user.token_version:
        logger.info("token rejected: revoked or disabled id=%s", user.id)
        raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers=challenge)
    # PR-2: an administrator is admitted only with a token that went through the second factor, so
    # a token issued before it existed (no `amr`) does not survive the deployment.
    if user.role is UserRole.ADMIN and "otp" not in claims.methods:
        logger.info("token rejected: no second factor id=%s", user.id)
        raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers=challenge)
    return user


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    settings: AppSettings,
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> User:
    return authenticate(credentials, settings, users)


CurrentUser = Annotated[User, Depends(get_current_user)]


def _require_role(*roles: UserRole) -> Callable[[User], User]:
    """Admit the named roles only: a role added later is refused until a guard names it."""

    def guard(user: CurrentUser) -> User:
        if user.role not in roles:
            raise ForbiddenError("You do not have permission to perform this action")
        return user

    return guard


require_teacher = _require_role(UserRole.TEACHER)
require_student = _require_role(UserRole.STUDENT)
require_course_user = _require_role(UserRole.TEACHER, UserRole.STUDENT)
require_admin = _require_role(UserRole.ADMIN)


def require_usage_dashboard(
    admin: Annotated[User, Depends(require_admin)], settings: AppSettings
) -> User:
    """The administrator of an installation that switched the usage figures on; else a 404."""
    if not settings.llm_usage_dashboard_enabled:
        raise NotFoundError("Resource not found")
    return admin


def get_usage_dashboard_service(db: DbSession, settings: AppSettings) -> UsageDashboardService:
    return UsageDashboardService(
        LLMUsageRepository(db),
        prices=parse_prices(settings.llm_usage_prices),
        retention_days=settings.llm_usage_retention_days,
        daily_attempts_limit=settings.llm_usage_daily_attempts_limit,
        monthly_cost_limit_usd=settings.llm_usage_monthly_cost_limit_usd,
        recording=settings.llm_usage_metering_enabled,
    )


def require_ai_quality_dashboard(
    admin: Annotated[User, Depends(require_admin)], settings: AppSettings
) -> User:
    """The administrator of an installation that switched the quality results on; else a 404."""
    if not settings.ai_quality_dashboard_enabled:
        raise NotFoundError("Resource not found")
    return admin


def get_rag_quality_service() -> RagQualityService:
    return RagQualityService(RagQualityRepository())


def require_teacher_activity(
    teacher: Annotated[User, Depends(require_teacher)], settings: AppSettings
) -> User:
    """The teacher of an installation that switched the capability on; others see a 404.

    The role check runs first, so a student or an anonymous caller gets the same refusal whether
    or not the capability is on.
    """
    if not settings.teacher_activity_enabled:
        raise NotFoundError("Resource not found")
    return teacher


def require_teacher_topics(
    teacher: Annotated[User, Depends(require_teacher_activity)], settings: AppSettings
) -> User:
    """As `require_teacher_activity`, with the switch of the topics also on."""
    if not settings.teacher_topics_enabled:
        raise NotFoundError("Resource not found")
    return teacher


def require_teacher_signals(
    teacher: Annotated[User, Depends(require_teacher_topics)], settings: AppSettings
) -> User:
    """As `require_teacher_topics`, with the switch of the learning signals also on."""
    if not settings.teacher_signals_enabled:
        raise NotFoundError("Resource not found")
    return teacher


def require_student_preferences(
    student: Annotated[User, Depends(require_student)], settings: AppSettings
) -> User:
    """The student of an installation that switched the capability on; others see a 404.

    The role check runs first, so a teacher or an anonymous caller gets the same refusal whether
    or not the capability is on. The two deletion routes do not use this guard: a student can
    always remove what was stored.
    """
    if not settings.student_preferences_enabled:
        raise NotFoundError("Resource not found")
    return student


def require_practice_questions(
    teacher: Annotated[User, Depends(require_teacher)], settings: AppSettings
) -> User:
    """The teacher of an installation that switched the capability on; others see a 404."""
    if not settings.practice_questions_enabled:
        raise NotFoundError("Resource not found")
    return teacher


def require_student_practice(
    student: Annotated[User, Depends(require_student)], settings: AppSettings
) -> User:
    """A consented student of an installation with both practice switches on.

    Order: authentication and role, then the switches (`404`), then the current consent
    (`403 CONSENT_REQUIRED`), so an installation that has this off says nothing about the account.
    """
    if not (settings.practice_questions_enabled and settings.student_practice_enabled):
        raise NotFoundError("Resource not found")
    if not has_current_consent(student, settings):
        raise ConsentRequiredError()
    return student


def require_practice_history(
    student: Annotated[User, Depends(require_student)], settings: AppSettings
) -> User:
    """A student of an installation with the three practice switches on. Reading what was saved
    needs no consent, as with conversations; deleting uses `require_student` only."""
    if not (
        settings.practice_questions_enabled
        and settings.student_practice_enabled
        and settings.practice_history_enabled
    ):
        raise NotFoundError("Resource not found")
    return student


def require_learning_progress(
    student: Annotated[User, Depends(require_student)], settings: AppSettings
) -> User:
    """A student of an installation with the four switches on. Reading needs no consent, as with
    the history; nothing is written."""
    if not (
        settings.practice_questions_enabled
        and settings.student_practice_enabled
        and settings.practice_history_enabled
        and settings.learning_progress_enabled
    ):
        raise NotFoundError("Resource not found")
    return student


def require_adaptive_recommendations(
    student: Annotated[User, Depends(require_student)], settings: AppSettings
) -> User:
    """A student of an installation with the five switches on. Reading needs no consent, as with
    the history; nothing is written."""
    if not (
        settings.practice_questions_enabled
        and settings.student_practice_enabled
        and settings.practice_history_enabled
        and settings.learning_progress_enabled
        and settings.adaptive_recommendations_enabled
    ):
        raise NotFoundError("Resource not found")
    return student


def require_practice_history_save(
    student: Annotated[User, Depends(require_practice_history)], settings: AppSettings
) -> User:
    """Saving also needs the consent of the current policy (checked again under lock)."""
    if not has_current_consent(student, settings):
        raise ConsentRequiredError()
    return student


def enforce_practice_save_rate_limit(
    request: Request, student: Annotated[User, Depends(require_practice_history_save)]
) -> None:
    """Per authenticated student, never per address."""
    limiter: RateLimiter = request.app.state.practice_save_rate_limiter
    limiter.check(str(student.id))


def get_practice_progress_service(db: DbSession) -> PracticeProgressService:
    return PracticeProgressService(PracticeAttemptRepository(db))


def get_practice_recommendation_service(db: DbSession) -> PracticeRecommendationService:
    return PracticeRecommendationService(PracticeAttemptRepository(db))


def get_practice_assessment_service(
    db: DbSession,
    settings: AppSettings,
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> PracticeAssessmentService:
    return PracticeAssessmentService(
        PracticeAttemptRepository(db), EnrollmentRepository(db), users, settings
    )


def get_preference_service(
    db: DbSession,
    settings: AppSettings,
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> PreferenceService:
    return PreferenceService(PreferenceRepository(db), EnrollmentRepository(db), users, settings)


def get_document_topic_service(db: DbSession) -> DocumentTopicService:
    return DocumentTopicService(TopicRepository(db))


def get_activity_db(
    request: Request,
    teacher: Annotated[User, Depends(require_teacher_activity)],
    request_db: DbSession,
) -> Iterator[Session]:
    """A session of its own for the activity read: one read-only `REPEATABLE READ` snapshot.

    The marker of the subject and the facts it filters must come from the same moment: with the
    default level each statement sees what was committed at its own start, so a read that overlaps
    the commit of a removal could pair the old marker with the new cohort. The level cannot change
    after a statement ran, and the authentication of the request has run some in the shared
    session, so the read gets its own and sets the level before its first statement.

    The shared session is closed first: it only authenticated the caller, and keeping its
    connection while a second one is taken would hold two pooled connections per request, so that
    a burst of reads could take the whole pool and block every other route (review finding M-1).
    The authenticated user keeps the attributes already loaded; nothing else reads that session.
    """
    del teacher  # ordering only: the caller is authenticated before the snapshot opens
    request_db.close()
    factory: sessionmaker[Session] = request.app.state.session_factory
    session = factory()
    try:
        session.connection(
            execution_options={"isolation_level": "REPEATABLE READ", "postgresql_readonly": True}
        )
        yield session
    finally:
        session.rollback()
        session.close()


def get_topic_ranking_db(
    request: Request,
    teacher: Annotated[User, Depends(require_teacher_topics)],
    request_db: DbSession,
) -> Iterator[Session]:
    """The snapshot of the activity read, opened only when the topics are also on."""
    yield from get_activity_db(request, teacher, request_db)


def get_topic_ranking_service(
    db: Annotated[Session, Depends(get_topic_ranking_db)],
) -> TopicRankingService:
    return TopicRankingService(SubjectRepository(db), ActivityRepository(db), TopicRepository(db))


def get_learning_signal_db(
    request: Request,
    teacher: Annotated[User, Depends(require_teacher_signals)],
    request_db: DbSession,
) -> Iterator[Session]:
    """The snapshot of the activity read, opened only when the three switches are on."""
    yield from get_activity_db(request, teacher, request_db)


def get_learning_signal_service(
    db: Annotated[Session, Depends(get_learning_signal_db)],
) -> LearningSignalService:
    return LearningSignalService(
        SubjectRepository(db), ActivityRepository(db), TopicRepository(db), SignalRepository(db)
    )


def get_activity_service(db: Annotated[Session, Depends(get_activity_db)]) -> ActivityService:
    return ActivityService(SubjectRepository(db), ActivityRepository(db))
