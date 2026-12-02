import logging
from datetime import UTC, datetime

from app.core.config import Settings
from app.core.errors import InvalidConsentVersionError, UnauthorizedError
from app.core.security import TOKEN_ERROR_MESSAGE
from app.models.user import User
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class ConsentService:
    """Records and withdraws the acceptance of the privacy policy.

    Both writes start from the row re-read under a lock, never from the profile loaded at
    authentication: otherwise a withdrawal could answer 200 and leave a concurrent acceptance in
    force, or an acceptance could hide a withdrawal. The caller commits before it answers.
    """

    def __init__(self, settings: Settings, users: UserRepository) -> None:
        self._settings = settings
        self._users = users

    def record(self, user: User, version: str) -> User:
        current = self._settings.privacy_policy_version
        if version != current:
            raise InvalidConsentVersionError(
                "The privacy policy version is not the current one",
                details={"current_version": current},
            )
        locked = self._locked(user)
        locked.consent_version = version
        locked.consent_accepted_at = datetime.now(UTC)
        locked.consent_withdrawn_at = None
        locked.consent_withdrawn_version = None
        return locked

    def withdraw(self, user: User) -> tuple[User, bool]:
        """Move the accepted version aside. The second value says whether anything changed.

        The acceptance time stays as evidence. Without an accepted version (never accepted or
        already withdrawn) nothing is written.
        """
        locked = self._locked(user)
        if locked.consent_version is None:
            return locked, False
        locked.consent_withdrawn_version = locked.consent_version
        locked.consent_version = None
        locked.consent_withdrawn_at = datetime.now(UTC)
        return locked, True

    # Both lines are written after the commit: after a restore, the withdrawals are applied again
    # from them, so a refused write must leave none.
    @staticmethod
    def log_acceptance(user: User) -> None:
        logger.info("consent recorded id=%s version=%s", user.id, user.consent_version)

    @staticmethod
    def log_withdrawal(user: User) -> None:
        logger.info("consent withdrawn id=%s", user.id)

    def _locked(self, user: User) -> User:
        locked = self._users.lock_for_consent_write(user.id)
        if locked is None:
            raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers={"WWW-Authenticate": "Bearer"})
        return locked


def has_current_consent(user: User, settings: Settings) -> bool:
    """True only when the stored consent is for the version currently configured.

    Gates the chat (before the provider call and again when the turn is stored); the other
    endpoints do not require it, so a withdrawn user can still read and delete.
    """
    return user.consent_version == settings.privacy_policy_version
