import logging
from datetime import UTC, datetime

from app.core.config import Settings
from app.core.errors import InvalidCredentialsError, UnauthorizedError
from app.core.mfa import SECRET_BYTES, derive_secret, matching_step
from app.core.security import (
    PasswordService,
    decode_challenge,
    encode_access_token,
    encode_challenge,
)
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import MfaChallengeResponse, TokenResponse

logger = logging.getLogger(__name__)

INVALID_CREDENTIALS_MESSAGE = "Invalid email or password"


class AuthService:
    """Registration and authentication. Never logs emails, passwords, hashes or tokens."""

    def __init__(
        self, users: UserRepository, passwords: PasswordService, settings: Settings
    ) -> None:
        self._users = users
        self._passwords = passwords
        self._settings = settings

    def register_student(self, name: str, email: str, password: str) -> User:
        user = User(
            name=name,
            email=email,
            password_hash=self._passwords.hash(password),
        )  # the role is the server default `student`: the API role cannot insert it
        created = self._users.add(user)
        logger.info("user registered id=%s role=%s", created.id, created.role.value)
        return created

    def logout(self, user: User) -> bool:
        """Refuse every token of the account, this one included (the next request is a 401).

        The caller commits before it answers. False when the account is already gone.
        """
        revoked = self._users.revoke_tokens(user.id)
        if revoked:
            logger.info("logout id=%s", user.id)
        return revoked

    def login(self, email: str, password: str) -> TokenResponse | MfaChallengeResponse:
        user = self._users.get_by_email(email)
        if user is None:
            # Spend the same work as a real verification so timing does not reveal the account.
            self._passwords.verify_dummy(password)
            logger.info("login failed")
            raise InvalidCredentialsError(INVALID_CREDENTIALS_MESSAGE)
        # A disabled account fails exactly like a wrong password, after the same verification, so
        # neither the answer nor the time says that the account exists or is disabled.
        if not self._passwords.verify(password, user.password_hash) or user.disabled_at is not None:
            logger.info("login failed")
            raise InvalidCredentialsError(INVALID_CREDENTIALS_MESSAGE)
        if user.role is UserRole.ADMIN:
            # An administrator gets no token from the password alone: only a challenge, and only
            # when it can then complete the second factor. Not enrolled, or the key absent: the
            # same generic failure, so nobody holds a token without the factor.
            if self._factor_of(user) is None:
                logger.info("login failed")
                raise InvalidCredentialsError(INVALID_CREDENTIALS_MESSAGE)
            logger.info("login password ok id=%s", user.id)
            return MfaChallengeResponse(
                challenge=encode_challenge(user.id, user.token_version, self._settings),
                expires_in=self._settings.mfa_challenge_expire_seconds,
            )
        logger.info("login ok id=%s", user.id)
        return TokenResponse(
            access_token=encode_access_token(
                user.id, self._settings, token_version=user.token_version
            ),
            expires_in=self._settings.jwt_expire_minutes * 60,
        )

    def _factor_of(self, user: User) -> bytes | None:
        """The secret of an enrolled administrator, or None (not enrolled, or no master key)."""
        key = self._settings.mfa_master_key
        generation = user.mfa_generation
        if key is None or generation is None or generation <= 0:
            return None
        return derive_secret(key.get_secret_value().encode("utf-8"), user.id, generation)

    def verify_mfa(
        self, challenge: str, code: str, now: datetime | None = None
    ) -> TokenResponse | None:
        """Second step of an administrator's sign-in. None means refused (the caller commits the
        failure it recorded, then answers the generic 401); never says why.

        Order: challenge, account, lock, code, replay. A locked account is refused before any code
        is computed. A failed or replayed code counts against the account, in the database.
        """
        moment = now or datetime.now(UTC)
        try:
            claims = decode_challenge(challenge, self._settings, moment)
        except UnauthorizedError:
            self._spend_equal_work(code, moment)
            logger.info("mfa refused")
            return None
        user = self._users.get_by_id(claims.user_id)
        secret = None if user is None else self._factor_of(user)
        if (
            user is None
            or secret is None
            or user.role is not UserRole.ADMIN
            or user.disabled_at is not None
            or user.token_version != claims.token_version
        ):
            self._spend_equal_work(code, moment)
            logger.info("mfa refused")
            return None
        if user.mfa_locked_until is not None and user.mfa_locked_until > moment:
            logger.info("mfa refused: locked id=%s", user.id)
            return None
        step = matching_step(secret, code, moment)
        generation = user.mfa_generation
        if (
            step is None
            or generation is None
            or not self._users.accept_mfa_step(user.id, generation, step)
        ):
            self._users.record_mfa_failure(
                user.id, self._settings.mfa_max_failures, self._settings.mfa_lock_minutes
            )
            logger.info("mfa failed id=%s", user.id)
            return None
        logger.info("login ok id=%s", user.id)
        minutes = self._settings.admin_jwt_expire_minutes
        return TokenResponse(
            access_token=encode_access_token(
                user.id,
                self._settings,
                token_version=user.token_version,
                lifetime_minutes=minutes,
                methods=("pwd", "otp"),
            ),
            expires_in=minutes * 60,
        )

    @staticmethod
    def _spend_equal_work(code: str, moment: datetime) -> None:
        """Compute a code check against a throwaway secret, so a refusal that never reached the
        account costs about what one that did."""
        matching_step(bytes(SECRET_BYTES), code, moment)
