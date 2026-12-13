"""The preview that tells a student's conversations apart: their first question, as one line."""

import unicodedata

PREVIEW_MAX_LENGTH = 80
_ELLIPSIS = "…"
# Format characters that change how the visible ones join (emoji sequences, several scripts).
_JOINERS = frozenset("\u200c\u200d")
# Letters and symbols that are drawn blank.
_BLANKS = frozenset("\u115f\u1160\u2800\u3164\uffa0")


def preview_of(question: str | None) -> str | None:
    """Plain text of at most `PREVIEW_MAX_LENGTH` code points, or None if nothing is visible."""
    if question is None:
        return None
    spaced = " ".join(question.split())
    visible = "".join(
        c for c in spaced if c in _JOINERS or not unicodedata.category(c).startswith("C")
    )
    line = " ".join(visible.split())
    # At least one letter, number, punctuation mark or symbol that is actually drawn.
    if not any(c not in _BLANKS and unicodedata.category(c)[0] in "LNPS" for c in line):
        return None
    if len(line) <= PREVIEW_MAX_LENGTH:
        return line
    return line[: PREVIEW_MAX_LENGTH - 1].rstrip() + _ELLIPSIS
