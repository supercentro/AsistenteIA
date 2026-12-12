"""The token carries the account's token version (change `admin-security`, PR-1, AS-4).

The claim is `tv`. A token without it counts as version zero (tokens issued before the change);
anything that is not a plain non-negative integer is refused with the same generic error as every
other invalid token.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest

from app.core.config import Settings
from app.core.errors import UnauthorizedError
from app.core.security import (
    decode_access_claims,
    decode_access_token,
    encode_access_token,
)
from tests.constants import TEST_JWT_SECRET

NOW = datetime(2026, 10, 27, 12, 0, tzinfo=UTC)
USER_ID = uuid.UUID("11111111-2222-3333-4444-555555555555")


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url="postgresql+psycopg://u:p@localhost/x_test",
        jwt_secret=TEST_JWT_SECRET,
    )


def forge(settings: Settings, drop: tuple[str, ...] = (), **overrides: Any) -> str:
    claims: dict[str, Any] = {
        "sub": str(USER_ID),
        "iat": int(NOW.timestamp()),
        "exp": int((NOW + timedelta(minutes=60)).timestamp()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    claims.update(overrides)
    for name in drop:
        claims.pop(name, None)
    return jwt.encode(claims, TEST_JWT_SECRET, algorithm="HS256")


def test_a_new_token_carries_the_version_and_zero_by_default(settings: Settings) -> None:
    plain = encode_access_token(USER_ID, settings, now=NOW)
    versioned = encode_access_token(USER_ID, settings, now=NOW, token_version=7)

    def claims(token: str) -> dict[str, Any]:
        return jwt.decode(token, options={"verify_signature": False})

    assert claims(plain)["tv"] == 0
    assert claims(versioned)["tv"] == 7


def test_the_claims_give_back_the_user_and_the_version(settings: Settings) -> None:
    token = encode_access_token(USER_ID, settings, now=NOW, token_version=3)

    claims = decode_access_claims(token, settings, now=NOW)

    assert (claims.user_id, claims.token_version) == (USER_ID, 3)
    assert decode_access_token(token, settings, now=NOW) == USER_ID


def test_a_token_without_the_version_is_version_zero(settings: Settings) -> None:
    token = forge(settings, drop=("tv",))

    assert decode_access_claims(token, settings, now=NOW).token_version == 0


@pytest.mark.parametrize(
    "bad",
    [True, False, 1.0, 0.5, "1", "", None, [1], {"v": 1}, -1, -(2**63)],
)
def test_a_version_that_is_not_a_non_negative_integer_is_refused(
    settings: Settings, bad: object
) -> None:
    token = forge(settings, tv=bad)

    with pytest.raises(UnauthorizedError) as error:
        decode_access_claims(token, settings, now=NOW)

    assert error.value.message == "Invalid or expired token"


def test_a_huge_version_is_read_not_crashed_on(settings: Settings) -> None:
    token = forge(settings, tv=2**200)

    assert decode_access_claims(token, settings, now=NOW).token_version == 2**200


def test_every_earlier_rule_still_applies(settings: Settings) -> None:
    for token in (
        forge(settings, exp=int((NOW - timedelta(seconds=1)).timestamp())),
        forge(settings, drop=("aud",)),
        forge(settings, sub="not-a-uuid"),
    ):
        with pytest.raises(UnauthorizedError):
            decode_access_claims(token, settings, now=NOW)
