import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    FetchedValue,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserRole(enum.StrEnum):
    TEACHER = "teacher"
    STUDENT = "student"
    # Observability only: reaches no course data (change `admin-role`).
    ADMIN = "admin"


class User(Base):
    """Account of a teacher, a student or an administrator. See docs/data-model.md (`users`)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        # char_length = octet_length only when every character is single-byte, i.e. ASCII.
        CheckConstraint("octet_length(email) = char_length(email)", name="email_ascii"),
        CheckConstraint("token_version >= 0", name="token_version_non_negative"),
        CheckConstraint("mfa_failed_count >= 0", name="mfa_failed_count_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="user_role",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        # Registration does not name the role: the application database role cannot insert it, and
        # only the administrative commands (their own role) set `teacher` or `admin` (0006).
        server_default=text("'student'"),
    )
    # Never set on insert: the consent is recorded or withdrawn later with an UPDATE.
    # `FetchedValue()` keeps the four columns out of the INSERT, so the runtime roles need no INSERT
    # on them (DD-14 of change `database-least-privilege`); the default RETURNING reads them and
    # both roles can SELECT them.
    consent_version: Mapped[str | None] = mapped_column(
        String(20), nullable=True, server_default=FetchedValue()
    )
    consent_accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, server_default=FetchedValue()
    )
    # A withdrawal empties `consent_version` and keeps the version here (change
    # `personal-data-erasure`, B2), so a check of `consent_version` alone refuses the user.
    consent_withdrawn_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, server_default=FetchedValue()
    )
    consent_withdrawn_version: Mapped[str | None] = mapped_column(
        String(20), nullable=True, server_default=FetchedValue()
    )
    # Change `admin-security`. Every access token carries this number (`tv`) and is refused when it
    # differs from the row, so a logout, a reset or a disabling revokes the tokens issued before.
    # The server default keeps it out of the INSERT, which needs no grant on it.
    token_version: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("0"))
    # Set by the operator (`admin-disable`); a disabled account is refused at login and by every
    # token. Never set on insert, as the consent columns above.
    disabled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, server_default=FetchedValue()
    )
    # Second factor of an administrator (change `admin-security`, PR-2). Nothing secret is stored:
    # the secret is derived from `MFA_MASTER_KEY`, the account and the generation. NULL = never
    # enrolled, positive = enrolled, negative = reset (the absolute value is the last generation).
    mfa_generation: Mapped[int | None] = mapped_column(
        Integer, nullable=True, server_default=FetchedValue()
    )
    mfa_last_step: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True, server_default=FetchedValue()
    )
    mfa_failed_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    mfa_locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, server_default=FetchedValue()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
