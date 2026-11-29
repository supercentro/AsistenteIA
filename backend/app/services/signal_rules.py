"""Pure rules of the learning signals (change `learning-difficulty-signals`, design DD2 to DD5).

A question is read once: whether it declares non-understanding and whether it has a subject of its
own. Only those two facts, a time and topic identifiers go further; the text is not kept. Matching
uses a word trie, so its cost does not grow with the number of catalogue entries, and no regular
expression is built from user text.
"""

import re
import sys
import unicodedata
from collections.abc import Hashable, Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.services import signal_catalogue as catalogue

INHERITANCE_GAP = timedelta(minutes=30)
MINIMUM_PER_SIDE = 5
# What is read of one question: whole words of its first and last half. A chat question has at
# most 2 000 characters; without a bound, long ones decided the cost of the teacher's read.
MAX_READ_CHARS = 600


def _plain(point: int) -> str | None:
    """The base letter of an accented one, nothing for a lone combining mark."""
    character = chr(point)
    if unicodedata.combining(character):
        return ""
    decomposed = unicodedata.normalize("NFD", character)
    marks = decomposed[1:]
    if marks and all(map(unicodedata.combining, marks)):
        return decomposed[0]
    return None


# Built once. The table never makes a text longer; case folding can, at most threefold (Unicode
# decomposition made one character into eighteen). The work per character runs in C.
_ACCENTS = {
    point: plain for point in range(sys.maxunicode + 1) if (plain := _plain(point)) is not None
}
_WORD = re.compile(r"[^\W_]+")  # a fixed pattern: runs of `str.isalnum` characters
_CLAUSE_END = re.compile(
    r"[.,;:!?\u00bf\u00a1\u2026()\[\]{}\"\u00ab\u00bb\u201c\u201d\u2014\u2013|\n\r]+"
)


def _fold(text: str) -> str:
    return text.casefold().translate(_ACCENTS)


def words(text: str) -> list[str]:
    """Words of any script, case folded and without accents; everything else separates them."""
    return _WORD.findall(_fold(text))


def _in_word(character: str) -> bool:
    """A letter, a digit or the mark of a decomposed accent."""
    return character.isalnum() or bool(unicodedata.combining(character))


def _read_parts(text: str) -> tuple[str, ...]:
    """The text, or the whole words of its start and of its end.

    It reads a text already cut to one character beyond each half exactly as the original one, so
    the database can return only that (`signal_repository`).
    """
    if len(text) <= MAX_READ_CHARS:
        return (text,)
    half = MAX_READ_CHARS // 2
    head, tail = text[:half], text[-half:]
    if _in_word(text[half]):  # the head ends inside a word
        while head and _in_word(head[-1]):
            head = head[:-1]
    if _in_word(text[-half - 1]) or unicodedata.combining(tail[0]):  # the tail starts inside one
        start = 0
        while start < len(tail) and _in_word(tail[start]):
            start += 1
        tail = tail[start:]
    return head, tail


class _Trie:
    """Word sequences, looked up from every position of a text."""

    def __init__(self, entries: Iterable[str]) -> None:
        self._children: dict[str, _Trie] = {}
        self._ends = False
        for entry in entries:
            node = self
            for word in entry.split():
                child = node._children.get(word)
                if child is None:
                    child = node._children[word] = _Trie(())
                node = child
            node._ends = True

    def matches(self, tokens: Sequence[str]) -> list[range]:
        found: list[range] = []
        first_words = self._children
        if first_words.keys().isdisjoint(tokens):  # in C: most questions stop here
            return found
        count = len(tokens)
        for start, word in enumerate(tokens):
            node = first_words.get(word)
            end = start
            while node is not None:
                end += 1
                if node._ends:
                    found.append(range(start, end))
                node = node._children.get(tokens[end]) if end < count else None
        return found


class _Endings:
    """Phrases that a text may end with, grouped by length."""

    def __init__(self, entries: Iterable[str]) -> None:
        self._by_length: dict[int, set[tuple[str, ...]]] = {}
        for entry in entries:
            phrase = tuple(entry.split())
            self._by_length.setdefault(len(phrase), set()).add(phrase)

    def before(self, tokens: Sequence[str], end: int) -> bool:
        return any(
            length <= end and tuple(tokens[end - length : end]) in phrases
            for length, phrases in self._by_length.items()
        )


_DECLARATIONS = _Trie(catalogue.DECLARATIONS)
_EXCLUDED = _Trie(catalogue.EXCLUDED_PHRASES)
_CONTEXT = _Trie(catalogue.CONTEXT_DEPENDENT)
_REQUESTS = frozenset(tuple(entry.split()) for entry in catalogue.REQUESTS)
_NEGATORS = _Endings(catalogue.NEGATORS)
_FRAMES = _Endings(catalogue.NEGATING_FRAMES)
_REFUSALS = _Endings(catalogue.REFUSALS)


def _denied(clause: Sequence[str], hit: range) -> bool:
    """Whether the declaration at `hit` is negated by what precedes it in its clause."""
    if _FRAMES.before(clause, hit.start):
        return True
    if tuple(clause[hit.start : hit.stop]) in _REQUESTS:
        return _REFUSALS.before(clause, hit.start)  # "¿no me lo explicas?" asks
    if clause[hit.start].startswith("no"):
        return False  # the declaration is itself the negation: "no, no entiendo"
    end = hit.start
    while end and clause[end - 1] in catalogue.SKIPPED_AFTER_NEGATOR:
        end -= 1
    return _NEGATORS.before(clause, end)


def _declared(parts: Sequence[str]) -> set[int]:
    """Positions, among all the words read, of the declarations that stand in their clause."""
    found: set[int] = set()
    offset = 0
    for part in parts:
        for text in _CLAUSE_END.split(part):
            clause = _WORD.findall(text)
            if hits := _DECLARATIONS.matches(clause):
                excluded = {index for hit in _EXCLUDED.matches(clause) for index in hit}
                found |= {
                    offset + index
                    for hit in hits
                    if not all(position in excluded for position in hit)
                    and not _denied(clause, hit)
                    for index in hit
                }
            offset += len(clause)
    return found


@dataclass(frozen=True)
class Reading:
    declares: bool
    context_dependent: bool


def read_question(text: str) -> Reading:
    parts = [_fold(part) for part in _read_parts(text)]
    tokens = [token for part in parts for token in _WORD.findall(part)]
    # Clauses and negation only matter where a declaration appears at all.
    declared = _declared(parts) if _DECLARATIONS.matches(tokens) else set()
    matched = declared | {index for hit in _CONTEXT.matches(tokens) for index in hit}
    dependent = bool(matched) and all(
        index in matched or token in catalogue.FILLER for index, token in enumerate(tokens)
    )
    return Reading(declares=bool(declared), context_dependent=dependent)


@dataclass(frozen=True)
class Turn[TopicT: Hashable]:
    """One question and its answer, reduced to what the rules need."""

    asked_at: datetime
    declares: bool
    context_dependent: bool
    cited: frozenset[TopicT]  # topics of the pages its answer cited


def attribute[TopicT: Hashable](turns: Sequence[Turn[TopicT] | None]) -> list[frozenset[TopicT]]:
    """The topics of each turn of one conversation, in order.

    A question without a subject of its own takes the topics of the immediately preceding turn when
    that turn is at most `INHERITANCE_GAP` earlier; its own citation is ignored, because retrieval
    without history can cite anything. Any other question takes only what it cited. `None` stands
    for messages that are not a turn: no topic, and nothing is inherited across them.
    """
    attributed: list[frozenset[TopicT]] = []
    previous: frozenset[TopicT] = frozenset()
    previous_at: datetime | None = None
    for turn in turns:
        if turn is None:
            previous, previous_at = frozenset(), None
            attributed.append(frozenset())
            continue
        if turn.context_dependent:
            close = previous_at is not None and turn.asked_at - previous_at <= INHERITANCE_GAP
            found = previous if close else frozenset()
        else:
            found = turn.cited
        attributed.append(found)
        previous, previous_at = found, turn.asked_at
    return attributed


def can_be_listed(asked: int, signalled: int) -> bool:
    """At least `MINIMUM_PER_SIDE` students with a signal and as many without one."""
    return signalled >= MINIMUM_PER_SIDE and asked - signalled >= MINIMUM_PER_SIDE
