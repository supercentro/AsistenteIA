import uuid
from typing import Any, cast

from psycopg import errors as pg_errors
from sqlalchemy import CursorResult, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models.user import User, UserRole


class UserRepository:
    """All data access for users. Emails are expected in lowercase."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> User:
        """Insert a user; a duplicate email raises `ConflictError` and keeps the session usable."""
        try:
            with self._session.begin_nested():
                self._session.add(user)
                self._session.flush()
        except IntegrityError as exc:
            if isinstance(exc.orig, pg_errors.UniqueViolation):
                raise ConflictError("Email already registered") from None
            raise
        return user

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self._session.get(User, user_id)

    def is_registered(self, user_id: uuid.UUID) -> bool:
        """True while the account is in the database. A query of its own, never the identity map:
        an instance loaded earlier says nothing about a row deleted since."""
        return self._session.execute(select(User.id).where(User.id == user_id)).first() is not None

    def lock_for_consent_write(self, user_id: uuid.UUID) -> User | None:
        """Re-read the row locked until the transaction ends, replacing what was already loaded.

        `FOR NO KEY UPDATE`: two consent writes of one account wait for each other and for a chat
        turn being stored, without blocking inserts that only reference the user.
        """
        statement = select(User).where(User.id == user_id).with_for_update(key_share=True)
        return self._session.execute(
            statement.execution_options(populate_existing=True)
        ).scalar_one_or_none()

    def lock_for_consent_read(self, user_id: uuid.UUID) -> User | None:
        """Re-read the row with a shared lock: no consent write can commit before this
        transaction ends."""
        statement = select(User).where(User.id == user_id).with_for_update(read=True)
        return self._session.execute(
            statement.execution_options(populate_existing=True)
        ).scalar_one_or_none()

    def delete_by_id(self, user_id: uuid.UUID) -> bool:
        """Delete one account by primary key; its dependants go with it (`ON DELETE CASCADE`).

        The only place where a user is deleted. Returns False when no row matched (the account is
        already gone). A teacher who still owns a subject raises `ConflictError`: the subject
        foreign key is `RESTRICT`, and the refusal comes from this very statement, not from a count
        taken earlier.
        """
        try:
            with self._session.begin_nested():
                result = cast(
                    "CursorResult[Any]",
                    self._session.execute(delete(User).where(User.id == user_id)),
                )
        except IntegrityError as exc:
            if isinstance(exc.orig, pg_errors.ForeignKeyViolation):
                raise ConflictError("The account owns subjects and cannot be deleted") from None
            raise
        return bool(result.rowcount == 1)

    def get_by_email(self, email: str) -> User | None:
        return self._session.execute(select(User).where(User.email == email)).scalar_one_or_none()

    def revoke_tokens(self, user_id: uuid.UUID) -> bool:
        """Refuse every token issued so far to the account: its version moves up by one.

        One atomic statement, so concurrent revocations never lose an increment. Returns False
        when the account does not exist.
        """
        result = cast(
            "CursorResult[Any]",
            self._session.execute(
                update(User).where(User.id == user_id).values(token_version=User.token_version + 1)
            ),
        )
        return bool(result.rowcount == 1)

    def get_administrator_by_email(self, email: str) -> User | None:
        """The account with this email only if its role is `admin`; used by the operator commands,
        which must not reveal whether the email belongs to another role."""
        return self._session.execute(
            select(User).where(User.email == email, User.role == UserRole.ADMIN)
        ).scalar_one_or_none()

    def reset_administrator_password(self, user_id: uuid.UUID, password_hash: str) -> bool:
        """Replace the hash of an administrator and revoke its tokens, in one statement."""
        result = cast(
            "CursorResult[Any]",
            self._session.execute(
                update(User)
                .where(User.id == user_id, User.role == UserRole.ADMIN)
                .values(password_hash=password_hash, token_version=User.token_version + 1)
            ),
        )
        return bool(result.rowcount == 1)

    def disable_administrator(self, user_id: uuid.UUID) -> bool:
        """Disable an administrator (the first time stamp is kept) and revoke its tokens."""
        result = cast(
            "CursorResult[Any]",
            self._session.execute(
                update(User)
                .where(User.id == user_id, User.role == UserRole.ADMIN)
                .values(
                    disabled_at=func.coalesce(User.disabled_at, func.now()),
                    token_version=User.token_version + 1,
                )
            ),
        )
        return bool(result.rowcount == 1)

    def enable_administrator(self, user_id: uuid.UUID) -> bool:
        """Clear the disabled state. The version is not touched: tokens of before stay refused."""
        result = cast(
            "CursorResult[Any]",
            self._session.execute(
                update(User)
                .where(User.id == user_id, User.role == UserRole.ADMIN)
                .values(disabled_at=None)
            ),
        )
        return bool(result.rowcount == 1)

    def revoke_administrator_tokens(self, user_id: uuid.UUID) -> bool:
        result = cast(
            "CursorResult[Any]",
            self._session.execute(
                update(User)
                .where(User.id == user_id, User.role == UserRole.ADMIN)
                .values(token_version=User.token_version + 1)
            ),
        )
        return bool(result.rowcount == 1)
