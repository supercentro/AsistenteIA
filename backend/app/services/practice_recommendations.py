"""What to practise next (change `adaptive-learning-recommendations`): pure, fixed rules.

The rules read only what saved practice already holds (the cumulative figures per topic and the
coverage per document) and nothing is stored, scored or predicted. The thresholds are the ones of
`practice_progress` and the number of items is a convention: none has pedagogical validation.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from app.services.practice_progress import TopicFigures

MAX_ITEMS = 5

Kind = Literal["reinforce", "look", "continue", "start"]

_RANK: dict[Kind, int] = {"reinforce": 0, "look": 1, "continue": 2, "start": 3}


@dataclass(frozen=True)
class DocumentCoverage:
    """Published questions of a document, how many the student answered at their current
    revision, and whether the student has any saved attempt of it."""

    document_id: uuid.UUID
    filename: str
    published: int
    answered: int
    practised: bool


@dataclass(frozen=True)
class Recommendation:
    kind: Kind
    document_id: uuid.UUID
    filename: str
    title: str | None
    answered: int
    correct: int | None
    published: int | None
    few: bool


def _from_topic(topic: TopicFigures) -> Recommendation | None:
    if topic.suggestion not in ("reinforce", "look"):
        return None
    return Recommendation(
        kind=topic.suggestion,
        document_id=topic.document_id,
        filename=topic.filename,
        title=topic.title,
        answered=topic.answered,
        correct=topic.correct,
        published=None,
        few=topic.few,
    )


def _from_document(document: DocumentCoverage) -> Recommendation | None:
    if document.published == 0 or document.answered >= document.published:
        return None
    return Recommendation(
        kind="continue" if document.practised else "start",
        document_id=document.document_id,
        filename=document.filename,
        title=None,
        answered=document.answered,
        correct=None,
        published=document.published,
        few=False,
    )


def _order(item: Recommendation) -> tuple[object, ...]:
    if item.kind in ("reinforce", "look"):
        share = (item.correct or 0) * 1_000_000 // max(item.answered, 1)
        return (
            _RANK[item.kind],
            share,
            item.filename,
            item.title is None,
            item.title or "",
            str(item.document_id),
        )
    left = (item.published or 0) - item.answered
    return (_RANK[item.kind], -left, item.filename, str(item.document_id))


def recommend(
    topics: Sequence[TopicFigures], documents: Sequence[DocumentCoverage], attempts: int
) -> tuple[list[Recommendation], int]:
    """The items to show (at most `MAX_ITEMS`) and how many qualified.

    Nothing is recommended without a saved attempt: otherwise the list would be the question bank
    in another order and not based on the student's practice.
    """
    if attempts == 0:
        return [], 0
    # The figures given here already count published questions only (the repository filters
    # them). This keeps the pure rule safe on its own: a topic of a document with no published
    # question is never recommended.
    practisable = {doc.document_id for doc in documents if doc.published > 0}
    found = [
        item
        for topic in topics
        if topic.document_id in practisable and (item := _from_topic(topic)) is not None
    ]
    found += [item for doc in documents if (item := _from_document(doc)) is not None]
    found.sort(key=_order)
    return found[:MAX_ITEMS], len(found)
