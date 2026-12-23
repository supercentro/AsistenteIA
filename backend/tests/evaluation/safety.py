"""The refusal error and the secret scrubbing of the harness, with no dependency of any kind.

The judge scorer (change `rag-evaluation-framework`, design D3) runs where neither the product nor
its dependencies exist, so these two live apart from `guards.py`, which re-exports them.
"""

import re
from collections.abc import Iterable


class HarnessRefusedError(RuntimeError):
    """The harness refuses to run; the message never carries a secret."""


_URL_PASSWORD = re.compile(r"(://[^:/@\s]+:)[^@\s]+(@)")


def scrub(text: str, secrets: Iterable[str]) -> str:
    """Remove the given secrets and the password of any database URL from `text`."""
    cleaned = text
    for secret in sorted((s for s in secrets if s), key=len, reverse=True):
        cleaned = cleaned.replace(secret, "***")
    return _URL_PASSWORD.sub(r"\1***\2", cleaned)
