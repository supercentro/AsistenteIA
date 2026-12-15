"""Requests and responses of saved practice (change `practice-assessment`).

The figures of an attempt are the session figures; `ProgressResponse` holds the cumulative ones.
"""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.models.practice_attempt import MAX_ANSWERS
from app.schemas.practice import CorrectOption, PracticeQuestionTopic, Revision


class SubmittedAnswer(BaseModel):
    """What the student chose. Whether it is right is decided by the server only."""

    model_config = ConfigDict(extra="forbid")

    question_id: uuid.UUID
    revision: Revision
    selected_option: CorrectOption


def _once_each(answers: list[SubmittedAnswer]) -> list[SubmittedAnswer]:
    if len({answer.question_id for answer in answers}) != len(answers):
        raise ValueError("a question may be answered only once")
    return answers


class AttemptSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attempt_key: uuid.UUID
    answers: Annotated[
        list[SubmittedAnswer],
        Field(min_length=1, max_length=MAX_ANSWERS),
        AfterValidator(_once_each),
    ]


class AttemptSummary(BaseModel):
    """One attempt with its own (session) result."""

    id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    created_at: datetime
    answered: int
    correct: int
    percent: int


class AttemptSaved(BaseModel):
    attempt: AttemptSummary
    skipped: int
    removed_oldest: bool


class AttemptList(BaseModel):
    items: list[AttemptSummary]
    total: int


class AttemptQuestion(BaseModel):
    text: str
    options: list[str]
    correct_option: int
    explanation: str


class AttemptAnswer(BaseModel):
    question_id: uuid.UUID
    revision: int
    selected_option: int
    is_correct: bool
    topic: PracticeQuestionTopic | None
    # Only while the question is still published at the answered revision.
    question: AttemptQuestion | None


class AttemptDetail(AttemptSummary):
    answers: list[AttemptAnswer]


class CumulativeFigures(BaseModel):
    answered: int
    correct: int
    percent: int | None


class CumulativeTopic(BaseModel):
    document_id: uuid.UUID
    filename: str
    title: str | None
    answered: int
    correct: int
    percent: int
    suggestion: Literal["reinforce", "look", "none"]
    few: bool


class ProgressResponse(BaseModel):
    attempts: int
    subject: CumulativeFigures
    topics: list[CumulativeTopic]
