"""Reference reading of design.md DD2 to DD5 (declaration signal only), for planning checks.

Not product code: the product rules are written test-first later and must agree with this on the
frozen sets. A turn is (minute, question, cited_topics).
"""

import json
import pathlib
import unicodedata

CATALOGUE_PATH = pathlib.Path(__file__).resolve().parents[2] / "examples" / "catalogue.json"
CATALOGUE = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
GAP_MINUTES, MINIMUM_GROUP = 30, 5


def words(text: str) -> list[str]:
    decomposed = unicodedata.normalize("NFKD", text)
    plain = "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()
    return "".join(c if c.isalnum() else " " for c in plain).split()


def _index(entries):
    """A trie of words: the cost of a text does not grow with the number of entries."""
    root: dict = {}
    for entry in entries:
        node = root
        for part in entry.split():
            node = node.setdefault(part, {})
        node[""] = True
    return root


DECLARATIONS = _index(CATALOGUE["declarations"])
EXCLUDED = _index(CATALOGUE["excluded_phrases"])
PHRASES = _index(CATALOGUE["context_dependent"])
FILLER = frozenset(CATALOGUE["filler"])


def _covered(tokens, trie) -> list[set[int]]:
    found = []
    for start in range(len(tokens)):
        node = trie
        for end in range(start, len(tokens)):
            node = node.get(tokens[end])
            if node is None:
                break
            if "" in node:
                found.append(set(range(start, end + 1)))
    return found


def declared_positions(tokens) -> set[int]:
    excluded = set().union(*_covered(tokens, EXCLUDED))
    return set().union(*(hit for hit in _covered(tokens, DECLARATIONS) if not hit <= excluded))


def declares(text: str) -> bool:
    return bool(declared_positions(words(text)))


def context_dependent(text: str) -> bool:
    tokens = words(text)
    matched = declared_positions(tokens) | set().union(*_covered(tokens, PHRASES))
    return bool(matched) and all(i in matched or t in FILLER for i, t in enumerate(tokens))


def attribute(turns):
    """Topics of each turn. A turn given as None is a group that is not a turn."""
    previous, previous_minute, out = set(), None, []
    for turn in turns:
        if turn is None:
            previous, previous_minute = set(), None
            out.append(set())
            continue
        minute, text, cited = turn
        close = previous_minute is not None and minute - previous_minute <= GAP_MINUTES
        topics = (set(previous) if close else set()) if context_dependent(text) else set(cited)
        out.append(topics)
        previous, previous_minute = topics, minute
    return out


def student_topics(conversations):
    """(topics asked about, topics with a declaration) for one student."""
    asked, signalled = set(), set()
    for turns in conversations:
        for turn, topics in zip(turns, attribute(turns)):
            if turn is None:
                continue
            asked |= topics
            if declares(turn[1]):
                signalled |= topics
    return asked, signalled


def listed(students):
    """students: {student: conversations}. {topic: (asked, with signal)} of the listed topics."""
    asked: dict[str, int] = {}
    signalled: dict[str, int] = {}
    for conversations in students.values():
        topics, flagged = student_topics(conversations)
        for topic in topics:
            asked[topic] = asked.get(topic, 0) + 1
        for topic in flagged:
            signalled[topic] = signalled.get(topic, 0) + 1
    return {
        topic: (asked[topic], count)
        for topic, count in sorted(signalled.items())
        if count >= MINIMUM_GROUP and asked[topic] - count >= MINIMUM_GROUP
    }
