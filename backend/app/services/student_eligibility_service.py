"""The operator commands that approve and revoke students for teacher aggregates (change
`activity-student-eligibility`). Never reachable over HTTP.

Rules: only an existing account with role `student` is accepted; anything else gets one refusal
that does not say which case it was; a batch is all or nothing, limited in size, and reported by
counts and line numbers, never by email.
"""

import unicodedata
import uuid
from collections.abc import Collection
from dataclasses import dataclass
from typing import Protocol, TextIO

from pydantic import TypeAdapter, ValidationError

from app.schemas.auth import Email

MAX_BATCH = 500
# What 500 addresses can need (320 characters each, and a line break), with room for blank lines.
# The standard input is never read beyond it.
MAX_INPUT_CHARS = MAX_BATCH * 400
REFUSAL = "No student account matches every email; nothing was changed"

_email_adapter: TypeAdapter[str] = TypeAdapter(Email)


class EligibilityRefused(Exception):  # noqa: N818 - a refusal of an operator command, not an error
    """The command changes nothing. The message never contains an email; `lines` are the line
    numbers (one-based) of a batch that were refused."""

    def __init__(self, message: str, lines: tuple[int, ...] = ()) -> None:
        super().__init__(message)
        self.lines = lines


class EligibilityStore(Protocol):
    def students_by_email(self, emails: Collection[str]) -> dict[str, uuid.UUID]: ...
    def approve(self, student_ids: Collection[uuid.UUID]) -> int: ...
    def revoke(self, student_ids: Collection[uuid.UUID]) -> int: ...


@dataclass(frozen=True)
class EligibilityResult:
    changed: int
    unchanged: int


def read_batch(stream: TextIO) -> list[tuple[int, str]]:
    """Read at most `MAX_INPUT_CHARS` characters of the stream and parse them; a longer input is
    refused without reading the rest."""
    try:
        text = stream.read(MAX_INPUT_CHARS + 1)
    except UnicodeDecodeError:
        raise EligibilityRefused("The input is not valid UTF-8; nothing was changed") from None
    if len(text) > MAX_INPUT_CHARS:
        raise EligibilityRefused("The input is larger than a batch can be; nothing was changed")
    return parse_batch(text)


def normalise_single(email: str) -> str:
    """The same normalisation as a line of a batch, for the `--email` form."""
    return email.rstrip("\r").strip(" \t").lower()


def _has_forbidden_character(email: str) -> bool:
    """A control or format character, a NUL, or a line or paragraph separator: never part of an
    address, and the cause of line numbers that do not match the file."""
    return any(unicodedata.category(char) in {"Cc", "Cf", "Zl", "Zp"} for char in email)


def parse_batch(text: str) -> list[tuple[int, str]]:
    """Non-blank lines as (line number, text), without duplicates (the first line is kept) and
    without the emails being validated yet. Lines are numbered by the line feed only (a carriage
    return before it is ignored), so the numbers match the file in any editor. Refused when it is
    empty or over the limit."""
    entries: list[tuple[int, str]] = []
    seen: set[str] = set()
    for number, raw in enumerate(text.split("\n"), start=1):
        line = raw.rstrip("\r").strip(" \t")
        if not line:
            continue
        key = line.lower()
        if key not in seen:
            seen.add(key)
            entries.append((number, key))
    if not entries:
        raise EligibilityRefused("The batch has no email; nothing was changed")
    if len(entries) > MAX_BATCH:
        raise EligibilityRefused(f"A batch holds at most {MAX_BATCH} emails; nothing was changed")
    return entries


class StudentEligibilityService:
    def __init__(self, store: EligibilityStore) -> None:
        self._store = store

    def approve(self, entries: list[tuple[int, str]]) -> EligibilityResult:
        ids = self._students(entries)
        changed = self._store.approve(ids)
        return EligibilityResult(changed=changed, unchanged=len(ids) - changed)

    def revoke(self, entries: list[tuple[int, str]]) -> EligibilityResult:
        ids = self._students(entries)
        changed = self._store.revoke(ids)
        return EligibilityResult(changed=changed, unchanged=len(ids) - changed)

    def _students(self, entries: list[tuple[int, str]]) -> list[uuid.UUID]:
        """The student ids of every entry, or a refusal naming the lines that are not students."""
        valid: dict[int, str] = {}
        for line, email in entries:
            if _has_forbidden_character(email):
                continue
            try:
                valid[line] = _email_adapter.validate_python(email)
            except (ValidationError, ValueError):
                continue
        found = self._store.students_by_email(set(valid.values())) if valid else {}
        refused = tuple(
            line for line, _ in entries if line not in valid or valid[line] not in found
        )
        if refused:
            raise EligibilityRefused(REFUSAL, lines=refused)
        return [found[valid[line]] for line, _ in entries]
