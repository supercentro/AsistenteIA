"""Practice questions of a subject, for its owning teacher (change `practice-question-bank`).

The same field rules apply to what the model writes and to what the teacher edits.
"""

import unicodedata
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.models.practice import (
    EXPLANATION_MAX_LENGTH,
    OPTION_COUNT,
    OPTION_MAX_LENGTH,
    QUESTION_MAX_LENGTH,
)
from app.schemas.validators import ensure_no_control_characters, has_visible_character

MAX_REQUESTED = 10
DEFAULT_REQUESTED = 5
_MAX_RAW = 4_000
_MAX_REVISION = 2_000_000_000


def _line(max_length: int) -> AfterValidator:
    def clean(value: str) -> str:
        """One line of plain text: control and surrogate characters are refused."""
        if any(unicodedata.category(char) == "Cs" for char in value):
            raise ValueError("contains characters that are not text")
        collapsed = " ".join(value.split())
        ensure_no_control_characters(collapsed)
        if not 1 <= len(collapsed) <= max_length:
            raise ValueError(f"must have between 1 and {max_length} characters")
        if not has_visible_character(collapsed):
            raise ValueError("must have a visible character")
        return collapsed

    return AfterValidator(clean)


def _distinct(options: list[str]) -> list[str]:
    if len({option.casefold() for option in options}) != len(options):
        raise ValueError("options must be different")
    return options


_Raw = StringConstraints(strict=True, max_length=_MAX_RAW)
QuestionText = Annotated[str, _Raw, _line(QUESTION_MAX_LENGTH)]
OptionText = Annotated[str, _Raw, _line(OPTION_MAX_LENGTH)]
Explanation = Annotated[str, _Raw, _line(EXPLANATION_MAX_LENGTH)]
Options = Annotated[
    list[OptionText],
    Field(min_length=OPTION_COUNT, max_length=OPTION_COUNT),
    AfterValidator(_distinct),
]
CorrectOption = Annotated[int, Field(strict=True, ge=0, lt=OPTION_COUNT)]
Revision = Annotated[int, Field(strict=True, ge=1, le=_MAX_REVISION)]


class PracticeGenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    count: Annotated[int, Field(strict=True, ge=1, le=MAX_REQUESTED)] = DEFAULT_REQUESTED
    # Read as text so that a malformed identifier is the same 404 as an unknown one.
    topic_id: Annotated[str, StringConstraints(strict=True, max_length=100)] | None = None


class PracticeQuestionEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revision: Revision
    text: QuestionText
    options: Options
    correct_option: CorrectOption
    explanation: Explanation


class PracticeRevisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revision: Revision


class PracticeSourceView(BaseModel):
    page_number: int | None
    snippet: str


class PracticeQuestionTopic(BaseModel):
    """The topic a question was generated from, as it was then."""

    title: str
    start_page: int
    end_page: int


class PracticeQuestionView(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    state: Literal["draft", "published"]
    text: str
    options: list[str]
    correct_option: int
    explanation: str
    revision: int
    topic: PracticeQuestionTopic | None
    sources: list[PracticeSourceView]
    created_at: datetime
    updated_at: datetime


class PracticeTopicOption(BaseModel):
    """A current topic of the document, to generate questions from."""

    id: uuid.UUID
    title: str
    start_page: int
    end_page: int


class PracticeQuestionList(BaseModel):
    items: list[PracticeQuestionView]
    topics: list[PracticeTopicOption]


class PracticeGenerationResponse(BaseModel):
    items: list[PracticeQuestionView]
    discarded: int
    duplicates: int


class StudentPracticeDocument(BaseModel):
    document_id: uuid.UUID
    filename: str
    question_count: int


class StudentPracticeDocumentList(BaseModel):
    items: list[StudentPracticeDocument]


class StudentPracticeQuestion(BaseModel):
    """What practising needs, and nothing of the teacher's review (state, dates). The revision
    names what was answered when the practice is saved."""

    id: uuid.UUID
    revision: int
    text: str
    options: list[str]
    correct_option: int
    explanation: str
    topic: PracticeQuestionTopic | None
    sources: list[PracticeSourceView]


class StudentPracticeQuestionList(BaseModel):
    filename: str
    items: list[StudentPracticeQuestion]
