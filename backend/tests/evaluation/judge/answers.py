"""What of a stored answer is judged, and which answers are abstentions (fixed rules)."""

import re

# The last line that opens a footer: "Fuente:", "**Fuentes:**", ...
_FOOTER = re.compile(r"^[ \t]*[*_]*Fuentes?[*_]*[ \t]*:[*_]*", re.MULTILINE | re.IGNORECASE)
_FILE = re.compile(r"\.(md|pdf)\b", re.IGNORECASE)
_ITEM = re.compile(r"^\s*[*\-•]\s")
# What may follow "Fuente:" on its own line: files, pages, markers and punctuation.
_REFERENCE_WORDS = re.compile(
    r"[\w-]+\.(?:md|pdf)\b|\bp(?:á|a)ginas?\s*\d+(?:\s*[-y]\s*\d+)?|\[\d+\]|[\s*_\[\](),.;:-]|\by\b",
    re.IGNORECASE,
)
# A citation as the product reads it (`prompt_builder`), with the space before it. Glued to a word
# it is something else, such as `a[1]`.
_MARKER = re.compile(r"(?:[ \t]+|(?<![\w\]]))(?:\[\d{1,3}(?:\s*,\s*\d{1,3})*\])+")
_ABSTENTION = re.compile(
    r"^[\s*_]*(el material|el contexto|la información)[*_]*( proporcionad[oa])?"
    r"( en el contexto)?[*_]* no (contiene|menciona|incluye|proporciona|especifica|detalla|"
    r"indica|ofrece|explica)\b",
    re.IGNORECASE,
)


def strip_source_footer(answer: str) -> str:
    """The answer without a trailing list of source files; anything doubtful is kept."""
    matches = list(_FOOTER.finditer(answer))
    if not matches:
        return answer
    start = matches[-1].start()
    first, *rest = answer[start:].strip().split("\n")
    lines = [line for line in rest if line.strip()]
    if _REFERENCE_WORDS.sub("", _FOOTER.sub("", first, count=1)):
        return answer
    if not all(_ITEM.match(line) and _FILE.search(line) for line in lines):
        return answer
    if not lines and not _FILE.search(first):
        return answer
    body = answer[:start].rstrip()
    return body or answer


def strip_citation_markers(answer: str, blocks: int) -> str:
    """The answer without the markers that point to retrieved blocks; anything else is kept."""

    def drop(match: re.Match[str]) -> str:
        ranks = [int(number) for number in re.findall(r"\d+", match.group(0))]
        return "" if all(1 <= rank <= blocks for rank in ranks) else match.group(0)

    return _MARKER.sub(drop, answer)


def is_abstention(answer: str) -> bool:
    """It opens by saying that the material does not contain what was asked."""
    return _ABSTENTION.match(answer) is not None


def relevancy_question(question: str, history: list[dict[str, str]], standalone: str | None) -> str:
    """What the answer is compared with: for a follow-up, only its approved standalone form."""
    if not history:
        return question
    if standalone is None:
        raise ValueError("no approved standalone question")
    return standalone
