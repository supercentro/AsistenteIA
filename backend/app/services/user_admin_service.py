from app.core.mfa import base32_secret, derive_secret, provisioning_uri
from app.core.security import PasswordService
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository


class UserAdminService:
    """Account creation and administrator recovery for administrative commands (never exposed over
    HTTP). Every operation on an existing account is limited to role `admin`; each one that returns
    False found no such administrator and changed nothing."""

    def __init__(self, users: UserRepository, passwords: PasswordService) -> None:
        self._users = users
        self._passwords = passwords

    def exists(self, email: str) -> bool:
        return self._users.get_by_email(email) is not None

    def create_account(self, name: str, email: str, password: str, role: UserRole) -> User:
        """Create an account with an Argon2id hash; an existing email raises `ConflictError`."""
        return self._users.add(
            User(name=name, email=email, password_hash=self._passwords.hash(password), role=role)
        )

    def find_administrator(self, email: str) -> User | None:
        return self._users.get_administrator_by_email(email)

    def reset_password(self, administrator: User, password: str) -> bool:
        """New Argon2id hash for the administrator; its tokens are revoked by the same statement."""
        return self._users.reset_administrator_password(
            administrator.id, self._passwords.hash(password)
        )

    def disable(self, administrator: User) -> bool:
        return self._users.disable_administrator(administrator.id)

    def enable(self, administrator: User) -> bool:
        return self._users.enable_administrator(administrator.id)

    def revoke_sessions(self, administrator: User) -> bool:
        return self._users.revoke_administrator_tokens(administrator.id)

    def enroll_factor(self, administrator: User, master_key: bytes) -> tuple[str, str] | None:
        """Provision the second factor: the `otpauth://` URI and the Base32 secret, to be shown
        once by the command. None when the account is already enrolled."""
        generation = self._users.enroll_administrator_factor(administrator.id)
        if generation is None:
            return None
        secret = derive_secret(master_key, administrator.id, generation)
        return provisioning_uri(secret, str(administrator.id)), base32_secret(secret)

    def reset_factor(self, administrator: User) -> bool:
        return self._users.reset_administrator_factor(administrator.id)
