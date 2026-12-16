"""Responses of the progress views (change `student-learning-progress`).

Only counts, whole percentages, dates and one neutral difference: no field names a level, a rank,
a goal or a recommendation, and nothing carries question text or a free-text value.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel


class EvolutionPoint(BaseModel):
    """One saved attempt: its own (session) result and the cumulative result after it."""

    attempt_id: uuid.UUID
    created_at: datetime
    answered: int
    correct: int
    session_percent: int
    cumulative_answered: int
    cumulative_correct: int
    cumulative_percent: int


class Coverage(BaseModel):
    """Published questions answered at their current revision, over the published ones."""

    answered: int
    published: int


class EvolutionResponse(BaseModel):
    document_id: uuid.UUID
    filename: str
    points: list[EvolutionPoint]
    # Percentage points between the first and the latest cumulative result; `null` below 3 attempts.
    change_points: int | None
    coverage: Coverage


class OverviewItem(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    attempts: int
    last_practised_at: datetime
    answered: int
    correct: int
    percent: int


class OverviewResponse(BaseModel):
    items: list[OverviewItem]
    total: int
