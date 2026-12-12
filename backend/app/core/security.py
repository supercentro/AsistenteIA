"""Password hashing (Argon2id) and access-token (HS256 JWT) primitives.

Nothing here logs: callers must never log passwords, hashes, tokens or the secret.
"""

import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings
from app.core.errors import UnauthorizedError

JWT_ALGORITHM = "HS256"
REQUIRED_CLAIMS = ["sub", "iat", "exp", "iss", "aud"]
TOKEN_ERROR_MESSAGE = "Invalid or expired token"  # noqa: S105 - error text, not a secret


class PasswordService:
    """Argon2id hashing. Defaults are the argon2-cffi (RFC 9106 low-memory) parameters.

    Tests pass small explicit costs to stay fast; production uses the defaults.
    """

    def __init__(
        self,
        time_cost: int | None = None,
        memory_cost: int | None = None,
        parallelism: int | None = None,
    ) -> None:
        params: dict[str, Any] = {
            name: value
            for name, value in (
                ("time_cost", time_cost),
                ("memory_cost", memory_cost),
                ("parallelism", parallelism),
            )
            if value is not None
        }
        self._hasher = PasswordHasher(**params)
        # Hash of a random value nobody knows: used to spend equal work for unknown accounts.
        self._dummy_hash = self._hasher.hash(secrets.token_urlsafe(32))

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        except (VerificationError, InvalidHashError):
            return False

    def verify_dummy(self, password: str) -> bool:
        """Perform a verification that always fails, with the same cost as a real one."""
        self.verify(password, self._dummy_hash)
        return False


@dataclass(frozen=True)
class AccessClaims:
    """What a valid access token says: the account and the version of its tokens."""

    user_id: uuid.UUID
    token_version: int
    # Authentication methods (RFC 8176 `amr`). Absent for teachers and students; an administrator
    # needs "otp" in it to be admitted (change `admin-security`, PR-2).
    methods: tuple[str, ...] = ()


def encode_access_token(
    user_id: uuid.UUID,
    settings: Settings,
    now: datetime | None = None,
    token_version: int = 0,
    lifetime_minutes: int | None = None,
    methods: tuple[str, ...] = (),
) -> str:
    """Sign a token of the account. `tv` is its token version: a later logout, reset or disabling
    changes the version on the account and so refuses this token (change `admin-security`).
    `methods` is written as `amr` only when given (administrators, after the second factor)."""
    issued_at = now or datetime.now(UTC)
    minutes = settings.jwt_expire_minutes if lifetime_minutes is None else lifetime_minutes
    claims: dict[str, Any] = {
        "sub": str(user_id),
        "tv": token_version,
        "iat": int(issued_at.timestamp()),
        "exp": int((issued_at + timedelta(minutes=minutes)).timestamp()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    if methods:
        claims["amr"] = list(methods)
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm=JWT_ALGORITHM)


def decode_access_claims(
    token: str, settings: Settings, now: datetime | None = None
) -> AccessClaims:
    """Return the account and token version of a valid token; one generic error otherwise.

    Signature, algorithm (HS256 only), issuer, audience and the presence of every required
    claim are checked by PyJWT. Expiry and issue time are checked here against `now` (no leeway)
    so tests can control the clock. A token without `tv` (issued before change `admin-security`)
    counts as version zero; a `tv` that is not a plain non-negative integer invalidates the token.
    """
    current = (now or datetime.now(UTC)).timestamp()
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={
                "require": REQUIRED_CLAIMS,
                "verify_exp": False,
                "verify_iat": False,
                "verify_nbf": False,
            },
        )
        exp, iat, subject = claims["exp"], claims["iat"], claims["sub"]
        for value in (exp, iat):
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise ValueError("non-numeric time claim")
        if current >= exp or iat > current:
            raise ValueError("token not currently valid")
        # Strict: the audience must be exactly ours (not a list) and the subject canonical.
        if claims["aud"] != settings.jwt_audience:
            raise ValueError("unexpected audience")
        user_id = uuid.UUID(str(subject))
        if not isinstance(subject, str) or str(user_id) != subject:
            raise ValueError("non-canonical subject")
        version = claims.get("tv", 0)
        if isinstance(version, bool) or not isinstance(version, int) or version < 0:
            raise ValueError("invalid token version")
        methods = claims.get("amr", [])
        if not isinstance(methods, list) or not all(isinstance(m, str) for m in methods):
            raise ValueError("invalid authentication methods")
        return AccessClaims(user_id=user_id, token_version=version, methods=tuple(methods))
    except (jwt.PyJWTError, ValueError, KeyError, TypeError):
        raise UnauthorizedError(
            TOKEN_ERROR_MESSAGE, headers={"WWW-Authenticate": "Bearer"}
        ) from None


CHALLENGE_TYPE = "mfa-challenge"


def challenge_audience(settings: Settings) -> str:
    """The audience of challenges: never the audience of access tokens, so neither is the other."""
    return f"{settings.jwt_audience}-mfa"


def encode_challenge(
    user_id: uuid.UUID, token_version: int, settings: Settings, now: datetime | None = None
) -> str:
    """A short-lived proof that the password was verified; it is not a session."""
    issued_at = now or datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "tv": token_version,
        "typ": CHALLENGE_TYPE,
        "iat": int(issued_at.timestamp()),
        "exp": int(
            (issued_at + timedelta(seconds=settings.mfa_challenge_expire_seconds)).timestamp()
        ),
        "iss": settings.jwt_issuer,
        "aud": challenge_audience(settings),
    }
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm=JWT_ALGORITHM)


def decode_challenge(
    challenge: str, settings: Settings, now: datetime | None = None
) -> AccessClaims:
    """The account and token version of a valid challenge; one generic error otherwise."""
    current = (now or datetime.now(UTC)).timestamp()
    try:
        claims = jwt.decode(
            challenge,
            settings.jwt_secret.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            audience=challenge_audience(settings),
            issuer=settings.jwt_issuer,
            options={
                "require": [*REQUIRED_CLAIMS, "typ", "tv"],
                "verify_exp": False,
                "verify_iat": False,
                "verify_nbf": False,
            },
        )
        exp, iat, subject, version = claims["exp"], claims["iat"], claims["sub"], claims["tv"]
        for value in (exp, iat):
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise ValueError("non-numeric time claim")
        if current >= exp or iat > current:
            raise ValueError("challenge not currently valid")
        if claims["aud"] != challenge_audience(settings) or claims["typ"] != CHALLENGE_TYPE:
            raise ValueError("not a challenge")
        user_id = uuid.UUID(str(subject))
        if not isinstance(subject, str) or str(user_id) != subject:
            raise ValueError("non-canonical subject")
        if isinstance(version, bool) or not isinstance(version, int) or version < 0:
            raise ValueError("invalid token version")
        return AccessClaims(user_id=user_id, token_version=version)
    except (jwt.PyJWTError, ValueError, KeyError, TypeError):
        raise UnauthorizedError(
            TOKEN_ERROR_MESSAGE, headers={"WWW-Authenticate": "Bearer"}
        ) from None
