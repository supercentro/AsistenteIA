"""Which statements of an answer are attached to each cited rank (design D3).

Deterministic rules, no model:

1. A sources section (a line that starts with `Fuente:` or `Fuentes:`, and everything after it) is
   shown to the reviewer as part of the answer but is not a statement, and its markers are ignored.
2. The rest is split into paragraphs and list items, and those into sentences. A full stop does not
   end a sentence after an initial or a known abbreviation, or when the next word is lower case.
3. A marker attaches to the sentence that contains it or that it directly follows (also after the
   full stop).
4. A marker at the end of a paragraph or list item that has several sentences attaches to all of
   them, except the sentences whose own markers name only other ranks (their statements belong
   to those ranks). Sentences with no marker, or that name this rank, are kept.
5. A marker with several ranks (`[2, 3]`) attaches its statements to each rank and names the other
   ranks as `co_ranks`.
"""

import re
from dataclasses import dataclass, field

_MARKER = re.compile(r"\[(\d{1,3}(?:\s*,\s*\d{1,3})*)\]")
_SOURCES_LINE = re.compile(r"^\W*fuentes?(?:\s+consultadas)?\s*\**\s*:", re.IGNORECASE)
_LIST_ITEM = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+")
_SENTENCE_END = re.compile(r"[.!?]+[\"”’)]*(?:\s*\[\d{1,3}(?:\s*,\s*\d{1,3})*\])*")
_ABBREVIATIONS = {
    "p", "pp", "pág", "págs", "etc", "ej", "núm", "vol", "cap", "fig", "sr", "sra", "dr", "dra",
    "aprox", "ca", "cf", "ed", "eds", "pt",
}  # fmt: skip


@dataclass(frozen=True)
class Attachment:
    """The statements of an answer that carry a rank, and the other ranks of the same markers."""

    statements: tuple[str, ...]
    co_ranks: tuple[int, ...]


@dataclass
class _Draft:
    statements: dict[str, tuple[int, int]] = field(default_factory=dict)  # text -> position
    co_ranks: set[int] = field(default_factory=set)


def _without_sources(answer: str) -> str:
    kept: list[str] = []
    for line in answer.splitlines():
        if _SOURCES_LINE.match(line):
            break
        kept.append(line)
    return "\n".join(kept)


def _blocks(text: str) -> list[str]:
    """Paragraphs and list items, each on one line."""
    blocks: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        if not line.strip():
            if current:
                blocks.append(" ".join(current))
                current = []
        elif _LIST_ITEM.match(line):
            if current:
                blocks.append(" ".join(current))
            current = [_LIST_ITEM.sub("", line, count=1).strip()]
        else:
            current.append(line.strip())
    if current:
        blocks.append(" ".join(current))
    return blocks


def _is_boundary(block: str, start: int, end: int) -> bool:
    word_start = start
    while word_start > 0 and (block[word_start - 1].isalpha() or block[word_start - 1] == "."):
        word_start -= 1
    word = block[word_start:start].rstrip(".").lower()
    if block[start] == "." and (len(word) == 1 or word in _ABBREVIATIONS):
        return False
    rest = block[end:].lstrip()
    return not rest or not rest[0].islower()


def _sentences(block: str) -> list[str]:
    sentences: list[str] = []
    begin = 0
    for match in _SENTENCE_END.finditer(block):
        if match.end() < len(block) and not block[match.end()].isspace():
            continue
        if _is_boundary(block, match.start(), match.end()):
            sentences.append(block[begin : match.end()].strip())
            begin = match.end()
    if block[begin:].strip():
        sentences.append(block[begin:].strip())
    return sentences


def split_sentences(text: str) -> list[str]:
    """The sentences of a text with the rules of this module (used to build controls)."""
    return [sentence for block in _blocks(text) for sentence in _sentences(block)]


def _ranks_named(sentence: str, chunk_count: int) -> set[int]:
    """The valid ranks (1..chunk_count) that the markers of a sentence name."""
    return {
        int(number)
        for marker in _MARKER.finditer(sentence)
        for number in marker.group(1).split(",")
        if 1 <= int(number) <= chunk_count
    }


def attach_statements(answer: str, chunk_count: int) -> dict[int, Attachment]:
    """Rank (1-based, inside the retrieved blocks) -> its statements and co-ranks."""
    drafts: dict[int, _Draft] = {}
    for block_index, block in enumerate(_blocks(_without_sources(answer))):
        sentences = _sentences(block)
        named = [_ranks_named(sentence, chunk_count) for sentence in sentences]
        for index, sentence in enumerate(sentences):
            for marker in _MARKER.finditer(sentence):
                ranks = sorted(
                    {int(n) for n in marker.group(1).split(",") if 1 <= int(n) <= chunk_count}
                )
                if not ranks:
                    continue
                tail = sentence[marker.end() :]
                closes_block = index == len(sentences) - 1 and not re.search(
                    r"\w", _MARKER.sub("", tail)
                )
                for rank in ranks:
                    # A block-final marker takes every sentence of the paragraph except those
                    # that cite only other ranks: their statements belong to those ranks.
                    attached = [
                        (position, text)
                        for position, (text, names) in enumerate(zip(sentences, named, strict=True))
                        if (not names or rank in names) and closes_block or position == index
                    ]
                    draft = drafts.setdefault(rank, _Draft())
                    for position, statement in attached:
                        draft.statements.setdefault(statement, (block_index, position))
                    draft.co_ranks.update(other for other in ranks if other != rank)
    return {
        rank: Attachment(
            tuple(sorted(draft.statements, key=lambda text: draft.statements[text])),
            tuple(sorted(draft.co_ranks)),
        )
        for rank, draft in sorted(drafts.items())
    }
