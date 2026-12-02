import logging
import uuid

from app.core.errors import PasswordConfirmationFailedError, UnauthorizedError
from app.core.security import TOKEN_ERROR_MESSAGE, PasswordService
from app.models.user import User
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class AccountService:
    """Deletes the caller's own account after the current password is confirmed.

    The password is checked against the hash loaded at authentication, without any row lock: the
    verification is slow on purpose and must not hold a transaction open. The delete does not
    depend on that read. The caller commits before it answers and logs afterwards.
    """

    def __init__(self, users: UserRepository, passwords: PasswordService) -> None:
        self._users = users
        self._passwords = passwords

    def delete(self, user: User, password: str) -> None:
        if not self._passwords.verify(password, user.password_hash):
            raise PasswordConfirmationFailedError("The password is not correct")
        if not self._users.delete_by_id(user.id):
            # Two deletions at once: the other one won, the account is already gone.
            raise UnauthorizedError(TOKEN_ERROR_MESSAGE, headers={"WWW-Authenticate": "Bearer"})

    @staticmethod
    def log_deletion(user_id: uuid.UUID) -> None:
        """Written after the commit: a replay from a line of a refused deletion would delete a
        live account. Only the identifier."""
        logger.info("account deleted id=%s", user_id)
