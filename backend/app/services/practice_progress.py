"""Cumulative figures of saved practice (change `practice-assessment`): pure rules.

Each question counts once, with its latest stored answer. Nothing is stored or inferred about the
student; the thresholds are the ones of the visit suggestions and have no pedagogical validation.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

MIN_ANSWERS_TO_REINFORCE = 3

Suggestion = Literal["reinforce", "look", "none"]


@dataclass(frozen=True)
class StoredAnswer:
    question_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    topic_title: str | None
    is_correct: bool
    created_at: datetime
    attempt_id: uuid.UUID


@dataclass(frozen=True)
class TopicFigures:
    document_id: uuid.UUID
    filename: str
    title: str | None
    answered: int
    correct: int
    percent: int
    suggestion: Suggestion
    few: bool


@dataclass(frozen=True)
class Figures:
    answered: int
    correct: int
    percent: int | None
    topics: list[TopicFigures]


def percent(correct: int, answered: int) -> int:
    """Whole percentage, halves up, as the browser rounds the figures of a visit."""
    return (correct * 200 + answered) // (2 * answered)


def _suggestion(correct: int, answered: int) -> Suggestion:
    wrong = answered - correct
    if wrong == 0:
        return "none"
    if answered >= MIN_ANSWERS_TO_REINFORCE and wrong * 2 >= answered:
        return "reinforce"
    return "look"


def progress(answers: Sequence[StoredAnswer]) -> Figures:
    latest: dict[uuid.UUID, StoredAnswer] = {}
    for answer in sorted(answers, key=lambda a: (a.created_at, a.attempt_id)):
        latest[answer.question_id] = answer

    groups: dict[tuple[uuid.UUID, str | None], list[StoredAnswer]] = {}
    for answer in latest.values():
        groups.setdefault((answer.document_id, answer.topic_title), []).append(answer)

    topics = []
    for (document_id, title), group in groups.items():
        right = sum(a.is_correct for a in group)
        topics.append(
            TopicFigures(
                document_id=document_id,
                filename=group[0].filename,
                title=title,
                answered=len(group),
                correct=right,
                percent=percent(right, len(group)),
                suggestion=_suggestion(right, len(group)),
                few=len(group) < MIN_ANSWERS_TO_REINFORCE,
            )
        )
    topics.sort(key=lambda t: (t.filename, str(t.document_id), t.title is None, t.title or ""))
    total = sum(a.is_correct for a in latest.values())
    return Figures(
        answered=len(latest),
        correct=total,
        percent=percent(total, len(latest)) if latest else None,
        topics=topics,
    )
