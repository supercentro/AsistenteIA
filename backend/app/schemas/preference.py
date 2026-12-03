"""Bodies of the explanation preferences API (change `student-learning-profile`)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.preference import AnswerLength, ExplanationStyle


class PreferencesUpdate(BaseModel):
    """Both choices from closed sets, each optional. Nothing else is accepted: a free-text field
    or an identifier of a student is a 422, and the value is never echoed back."""

    model_config = ConfigDict(extra="forbid")

    answer_length: AnswerLength | None = None
    explanation_style: ExplanationStyle | None = None


class PreferencesResponse(BaseModel):
    subject_id: uuid.UUID
    answer_length: AnswerLength | None
    explanation_style: ExplanationStyle | None
    updated_at: datetime | None
