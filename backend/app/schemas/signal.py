"""Response of the learning signals (change `learning-difficulty-signals`).

Aggregates per topic only: no field can hold text of a question or an answer, a student identifier,
a per-student figure or anything about a topic that is not listed.
"""

import uuid
from datetime import date

from pydantic import BaseModel

from app.schemas.activity import ActivityWindow
from app.schemas.topic import DocumentWithoutTopics, RestartedDocument


class SignalTopic(BaseModel):
    """A topic of one document with students who used a catalogue phrase (never a finding)."""

    topic_id: uuid.UUID
    title: str
    document_id: uuid.UUID
    filename: str
    start_page: int
    end_page: int
    counted_since: date
    students_asked: int
    students_with_signal: int


class LearningSignalsResponse(BaseModel):
    window: ActivityWindow
    minimum_group: int
    inheritance_gap_minutes: int
    catalogue_version: str
    topics_defined: int
    topics: list[SignalTopic]
    documents_without_topics: list[DocumentWithoutTopics]
    restarted_documents: list[RestartedDocument]
