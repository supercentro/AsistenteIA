"""Response of the practice recommendations (change `adaptive-learning-recommendations`).

Only kinds, identifiers, file names, topic titles and counts: no text of advice, no level, score,
rank or prediction, and no question text. The words are composed in the browser.
"""

import uuid
from typing import Literal

from pydantic import BaseModel


class RecommendationItem(BaseModel):
    kind: Literal["reinforce", "look", "continue", "start"]
    document_id: uuid.UUID
    filename: str
    title: str | None
    answered: int
    # Only for `reinforce` and `look`.
    correct: int | None
    # Only for `continue` and `start`.
    published: int | None
    few: bool


class RecommendationsResponse(BaseModel):
    attempts: int
    total: int
    items: list[RecommendationItem]
