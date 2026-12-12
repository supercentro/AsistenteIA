"""TOTP (RFC 6238), the derived secret, challenges and the factor settings (change `admin-security`,
PR-2). Fictitious keys only."""

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest
from pydantic import SecretStr, ValidationError

from app.core import mfa
from app.core.config import Settings
from app.core.errors import UnauthorizedError
from app.core.security import (
    challenge_audience,
    decode_access_claims,
    decode_challenge,
    encode_access_token,
    encode_challenge,
)
from tests.constants import TEST_JWT_SECRET, TEST_MFA_KEY

DB = "postgresql+psycopg://u:Passw0rd-long-enough-1@localhost/x_test"
KEY = TEST_MFA_KEY.encode()
USER = uuid.UUID("11111111-1111-4111-8111-111111111111")
OTHER = uuid.UUID("22222222-2222-4222-8222-222222222222")
RFC_SECRET = b"12345678901234567890"  # RFC 6238 appendix B, SHA-1
# (unix time, 8-digit value of the RFC); the six digits are its last six.
RFC_VECTORS = [
    (59, "94287082"),
    (1111111109, "07081804"),
    (1111111111, "14050471"),
    (1234567890, "89005924"),
    (2000000000, "69279037"),
    (20000000000, "65353130"),
]


def settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "database_url": DB,
        "jwt_secret": TEST_JWT_SECRET,
        "mfa_master_key": TEST_MFA_KEY,
        "google_api_key": "AIza-test-key-for-unit-tests-only",
        "embedder_backend": "fake",
        "llm_backend": "fake",
        "app_env": "test",
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize(("moment", "rfc"), RFC_VECTORS)
def test_the_codes_of_the_rfc_6238_vectors(moment: int, rfc: str) -> None:
    assert mfa.totp(RFC_SECRET, moment // 30) == rfc[-6:]


def test_a_code_is_accepted_one_step_each_side_and_no_further() -> None:
    now = datetime.fromtimestamp(1111111111, UTC)
    step = mfa.time_step(now)
    for offset, accepted in ((-2, False), (-1, True), (0, True), (1, True), (2, False)):
        code = mfa.totp(RFC_SECRET, step + offset)
        assert (mfa.matching_step(RFC_SECRET, code, now) == step + offset) is accepted, offset


@pytest.mark.parametrize(
    "code",
    ["", "12345", "1234567", "12345a", " 123456", "123 456", "１２３４５６", "+12345", "-12345"],
)
def test_a_malformed_code_never_matches(code: str) -> None:
    assert mfa.matching_step(RFC_SECRET, code) is None
    assert not mfa.is_well_formed(code)


def test_the_comparison_is_constant_time() -> None:
    source = Path(mfa.__file__).read_text(encoding="utf-8")
    assert "compare_digest" in source and "== code" not in source


def test_the_secret_is_stable_per_account_and_generation_and_differs_otherwise() -> None:
    first = mfa.derive_secret(KEY, USER, 1)

    assert first == mfa.derive_secret(KEY, USER, 1)
    assert len(first) == mfa.SECRET_BYTES
    assert first != mfa.derive_secret(KEY, OTHER, 1)  # another account
    assert first != mfa.derive_secret(KEY, USER, 2)  # a reset changes it
    assert first != mfa.derive_secret(b"another-key-" + KEY, USER, 1)


def test_the_provisioning_data_carries_no_email_and_the_secret_decodes_back() -> None:
    secret = mfa.derive_secret(KEY, USER, 1)
    uri = mfa.provisioning_uri(secret, str(USER))

    assert uri.startswith("otpauth://totp/AsistenteIA:")
    assert f"secret={mfa.base32_secret(secret)}" in uri and "@" not in uri
    assert "algorithm=SHA1" in uri and "digits=6" in uri and "period=30" in uri


# --- challenge and access tokens ------------------------------------------------------------------


def test_a_challenge_is_not_an_access_token_and_the_reverse() -> None:
    cfg = settings()
    challenge = encode_challenge(USER, 3, cfg)
    access = encode_access_token(USER, cfg, token_version=3, methods=("pwd", "otp"))

    assert decode_challenge(challenge, cfg).token_version == 3
    with pytest.raises(UnauthorizedError):
        decode_access_claims(challenge, cfg)
    with pytest.raises(UnauthorizedError):
        decode_challenge(access, cfg)
    assert challenge_audience(cfg) != cfg.jwt_audience


def test_a_challenge_expires_and_a_forged_one_is_refused() -> None:
    cfg = settings(mfa_challenge_expire_seconds=60)
    issued = datetime.now(UTC) - timedelta(seconds=61)

    with pytest.raises(UnauthorizedError):
        decode_challenge(encode_challenge(USER, 0, cfg, now=issued), cfg)
    forged = jwt.encode(
        {"sub": str(USER), "tv": 0, "typ": "mfa-challenge", "iss": cfg.jwt_issuer,
         "aud": challenge_audience(cfg), "iat": 0, "exp": 9999999999},
        "not-the-secret-not-the-secret-not-the-secret",
        algorithm="HS256",
    )  # fmt: skip
    with pytest.raises(UnauthorizedError):
        decode_challenge(forged, cfg)


def test_a_challenge_of_the_wrong_type_is_refused() -> None:
    cfg = settings()
    wrong = jwt.encode(
        {"sub": str(USER), "tv": 0, "typ": "access", "iss": cfg.jwt_issuer,
         "aud": challenge_audience(cfg), "iat": int(datetime.now(UTC).timestamp()),
         "exp": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp())},
        TEST_JWT_SECRET,
        algorithm="HS256",
    )  # fmt: skip
    with pytest.raises(UnauthorizedError):
        decode_challenge(wrong, cfg)


def test_the_methods_claim_is_written_only_when_given_and_read_strictly() -> None:
    cfg = settings()
    plain = encode_access_token(USER, cfg)
    both = encode_access_token(USER, cfg, methods=("pwd", "otp"), lifetime_minutes=15)

    assert decode_access_claims(plain, cfg).methods == ()
    assert decode_access_claims(both, cfg).methods == ("pwd", "otp")
    assert (
        jwt.decode(both, options={"verify_signature": False})["exp"]
        - jwt.decode(both, options={"verify_signature": False})["iat"]
        == 15 * 60
    )
    for bad in ("otp", [1], {"otp": 1}, None):
        token = jwt.encode(
            {**jwt.decode(plain, options={"verify_signature": False}), "amr": bad},
            TEST_JWT_SECRET,
            algorithm="HS256",
        )
        with pytest.raises(UnauthorizedError):
            decode_access_claims(token, cfg)


# --- settings: fail closed ------------------------------------------------------------------------


def test_the_factor_settings_default_to_the_decided_values_and_no_key() -> None:
    cfg = settings(mfa_master_key=None)

    assert cfg.mfa_master_key is None  # fail closed: no administrator can finish signing in
    assert (cfg.admin_jwt_expire_minutes, cfg.mfa_challenge_expire_seconds) == (15, 300)
    assert (cfg.mfa_max_failures, cfg.mfa_lock_minutes) == (5, 15)


@pytest.mark.parametrize(
    "key",
    ["short", "change_me_" * 5, "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", TEST_JWT_SECRET],
)
def test_a_weak_or_reused_master_key_is_refused_at_startup(key: str) -> None:
    with pytest.raises(ValidationError):
        settings(mfa_master_key=SecretStr(key))


@pytest.mark.parametrize(
    "override",
    [
        {"admin_jwt_expire_minutes": 0},
        {"admin_jwt_expire_minutes": 61},
        {"mfa_challenge_expire_seconds": 29},
        {"mfa_challenge_expire_seconds": 601},
        {"mfa_max_failures": 0},
        {"mfa_max_failures": 21},
        {"mfa_lock_minutes": 0},
    ],
)
def test_the_factor_limits_are_bounded(override: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        settings(**override)


def test_the_key_never_appears_in_the_representation_of_the_settings() -> None:
    assert TEST_MFA_KEY not in repr(settings()) and TEST_MFA_KEY not in str(settings())
