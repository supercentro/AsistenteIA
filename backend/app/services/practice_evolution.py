"""Evolution of saved practice over time (change `student-learning-progress`): pure rules.

The cumulative result after an attempt counts each distinct question once, with its latest answer
among that attempt and the earlier ones, so the last point equals the cumulative figure of
`practice_progress`. Nothing is stored or inferred about the student, and nothing here ranks,
grades or recommends: only counts, whole percentages and one neutral difference.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from app.services.practice_progress import percent

# Fewer attempts than this say too little to state a change. A convention aligned with the three
# questions of the review rules; it has no pedagogical validation.
MIN_ATTEMPTS_FOR_CHANGE = 3


@dataclass(frozen=True)
class EvolutionAnswer:
    attempt_id: uuid.UUID
    created_at: datetime
    question_id: uuid.UUID
    is_correct: bool


@dataclass(frozen=True)
class EvolutionPoint:
    attempt_id: uuid.UUID
    created_at: datetime
    answered: int
    correct: int
    session_percent: int
    cumulative_answered: int
    cumulative_correct: int
    cumulative_percent: int


def evolution(answers: Sequence[EvolutionAnswer]) -> list[EvolutionPoint]:
    """One point per attempt, in time order (ties by identifier, as the cumulative figures do)."""
    by_attempt: dict[tuple[datetime, uuid.UUID], list[EvolutionAnswer]] = {}
    for answer in answers:
        by_attempt.setdefault((answer.created_at, answer.attempt_id), []).append(answer)

    latest: dict[uuid.UUID, bool] = {}
    points: list[EvolutionPoint] = []
    for (created_at, attempt_id), group in sorted(by_attempt.items()):
        for answer in group:
            latest[answer.question_id] = answer.is_correct
        right = sum(answer.is_correct for answer in group)
        cumulative_right = sum(latest.values())
        points.append(
            EvolutionPoint(
                attempt_id=attempt_id,
                created_at=created_at,
                answered=len(group),
                correct=right,
                session_percent=percent(right, len(group)),
                cumulative_answered=len(latest),
                cumulative_correct=cumulative_right,
                cumulative_percent=percent(cumulative_right, len(latest)),
            )
        )
    return points


def change_in_points(points: Sequence[EvolutionPoint]) -> int | None:
    """Difference of the latest and the first cumulative percentage, with enough attempts only."""
    if len(points) < MIN_ATTEMPTS_FOR_CHANGE:
        return None
    return points[-1].cumulative_percent - points[0].cumulative_percent
