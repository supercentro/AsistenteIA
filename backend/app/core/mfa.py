"""Time-based one-time passwords (RFC 6238) with the standard library only.

Change `admin-security`, PR-2 (decisions AS-2 and AS-3). SHA-1, 6 digits, 30 second step. The secret
of an account is derived, never stored: `HMAC-SHA256(master_key, "mfa-v1" | user_id | generation)`
truncated to 20 bytes. Nothing here logs: callers must never log a secret, a code or the key.
"""

import base64
import hashlib
import hmac
import struct
import uuid
from datetime import UTC, datetime
from urllib.parse import quote

STEP_SECONDS = 30
DIGITS = 6
WINDOW = 1  # steps accepted on each side of the current one (clock skew)
SECRET_BYTES = 20
ISSUER = "AsistenteIA"


def derive_secret(master_key: bytes, user_id: uuid.UUID, generation: int) -> bytes:
    """The 20-byte secret of an account at a generation; stable, different per account."""
    message = b"mfa-v1" + user_id.bytes + struct.pack(">q", generation)
    return hmac.new(master_key, message, hashlib.sha256).digest()[:SECRET_BYTES]


def time_step(now: datetime | None = None) -> int:
    return int((now or datetime.now(UTC)).timestamp()) // STEP_SECONDS


def totp(secret: bytes, step: int) -> str:
    """The code of a time step (RFC 4226 dynamic truncation over HMAC-SHA1)."""
    digest = hmac.new(secret, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**DIGITS).zfill(DIGITS)


def is_well_formed(code: str) -> bool:
    """Exactly six ASCII digits; anything else is refused before any computation."""
    return len(code) == DIGITS and code.isascii() and code.isdigit()


def matching_step(secret: bytes, code: str, now: datetime | None = None) -> int | None:
    """The time step whose code equals `code` within the window, or None.

    Every step of the window is compared, in constant time, whatever the result, so the work does
    not depend on which step matched.
    """
    if not is_well_formed(code):
        return None
    current = time_step(now)
    found: int | None = None
    for step in range(current - WINDOW, current + WINDOW + 1):
        if hmac.compare_digest(totp(secret, step), code):  # the latest wins
            found = step
    return found


def base32_secret(secret: bytes) -> str:
    return base64.b32encode(secret).decode("ascii").rstrip("=")


def provisioning_uri(secret: bytes, account: str) -> str:
    """The `otpauth://` URI for an authenticator app. `account` is an identifier, never an email."""
    label = quote(f"{ISSUER}:{account}", safe=":")
    return (
        f"otpauth://totp/{label}?secret={base32_secret(secret)}&issuer={ISSUER}"
        f"&algorithm=SHA1&digits={DIGITS}&period={STEP_SECONDS}"
    )
