"""Generation and review of the practice questions of a teacher's material.

Change `practice-question-bank`. The service never commits and never calls the model: the endpoint
owns the transactions, so that none is open while the model answers. Question text is never logged.
"""

import logging
import random
import secrets
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, cast

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.core.errors import NotFoundError, PracticeConflictError
from app.models.document import DocumentStatus
from app.models.practice import PracticeQuestion, QuestionState
from app.repositories.practice_repository import Fragment, PracticeRepository, TopicSnapshot
from app.schemas.practice import (
    PracticeQuestionEdit,
    PracticeQuestionList,
    PracticeQuestionTopic,
    PracticeQuestionView,
    PracticeSourceView,
    PracticeTopicOption,
)
from app.services.document_service import DOCUMENT_NOT_FOUND_MESSAGE
from app.services.practice_rules import GeneratedQuestion, question_key, select_fragments

MAX_PER_DOCUMENT = 100
QUESTION_NOT_FOUND_MESSAGE = "Question not found"
TOPIC_NOT_FOUND_MESSAGE = "Topic not found"
_FOREIGN_KEY_VIOLATION = "23503"

logger = logging.getLogger(__name__)

# The order of the options is not left to the model. Tests replace it.
_shuffler: random.Random = secrets.SystemRandom()


@dataclass(frozen=True)
class Scope:
    teacher_id: uuid.UUID
    subject_id: uuid.UUID
    document_id: uuid.UUID


@dataclass(frozen=True)
class Prepared:
    fragments: list[Fragment]
    topic: TopicSnapshot | None


@dataclass(frozen=True)
class Stored:
    views: list[PracticeQuestionView]
    duplicates: int  # left out because the bank or the same answer already held the question
    over: int  # valid, but beyond the requested number


def _shuffled(item: GeneratedQuestion) -> tuple[list[str], int]:
    """The options in a random order and the new position of the correct one."""
    order = list(range(len(item.options)))
    _shuffler.shuffle(order)
    return [item.options[i] for i in order], order.index(item.correct_option)


class PracticeService:
    def __init__(self, questions: PracticeRepository) -> None:
        self._questions = questions

    def _require_document(self, scope: Scope) -> DocumentStatus:
        document = self._questions.document(
            teacher_id=scope.teacher_id,
            subject_id=scope.subject_id,
            document_id=scope.document_id,
        )
        if document is None:
            raise NotFoundError(DOCUMENT_NOT_FOUND_MESSAGE)
        return document.status

    def _require_room(self, scope: Scope, adding: int) -> None:
        stored = self._questions.stored_count(
            teacher_id=scope.teacher_id,
            subject_id=scope.subject_id,
            document_id=scope.document_id,
        )
        if stored + adding > MAX_PER_DOCUMENT:
            raise PracticeConflictError("limit_reached")

    def prepare(self, scope: Scope, *, count: int, topic_id: str | None) -> Prepared:
        """Everything that is checked before the model is called, and what it will be sent."""
        status = self._require_document(scope)
        topic = None if topic_id is None else self._topic(scope, topic_id)
        if status != DocumentStatus.READY:
            raise PracticeConflictError("not_ready")
        fragments = self._questions.fragments(
            teacher_id=scope.teacher_id,
            subject_id=scope.subject_id,
            document_id=scope.document_id,
            pages=None if topic is None else (topic.start_page, topic.end_page),
        )
        if not fragments:
            raise PracticeConflictError("no_material")
        self._require_room(scope, count)
        chosen = select_fragments([f.content for f in fragments])
        return Prepared([fragments[i] for i in chosen], topic)

    def _topic(self, scope: Scope, raw: str) -> TopicSnapshot:
        try:
            topic_id = uuid.UUID(raw)
        except ValueError:
            raise NotFoundError(TOPIC_NOT_FOUND_MESSAGE) from None
        topic = self._questions.topic(
            teacher_id=scope.teacher_id,
            subject_id=scope.subject_id,
            document_id=scope.document_id,
            topic_id=topic_id,
        )
        if topic is None:
            raise NotFoundError(TOPIC_NOT_FOUND_MESSAGE)
        return topic

    def store(
        self,
        scope: Scope,
        prepared: Prepared,
        generated: Sequence[GeneratedQuestion],
        *,
        requested: int,
    ) -> Stored:
        """Store the drafts, after checking again what may have changed during the call."""
        self._questions.lock_document(scope.document_id)
        if self._require_document(scope) != DocumentStatus.READY:
            raise PracticeConflictError("not_ready")
        # Read after the lock, so that a concurrent generation cannot add the same question.
        seen: set[str] = {question_key(q.text) for q in self._all(scope)}
        fresh: list[GeneratedQuestion] = []
        for item in generated:
            key = question_key(item.text)
            if key not in seen:
                seen.add(key)
                fresh.append(item)
        duplicates = len(generated) - len(fresh)
        over = max(len(fresh) - requested, 0)
        fresh = fresh[:requested]
        self._require_room(scope, len(fresh))
        topic = prepared.topic
        ids: set[uuid.UUID] = set()
        try:
            for item in fresh:
                options, correct = _shuffled(item)
                question = PracticeQuestion(
                    subject_id=scope.subject_id,
                    document_id=scope.document_id,
                    state=QuestionState.DRAFT.value,  # only a teacher publishes
                    text=item.text,
                    options=options,
                    correct_option=correct,
                    explanation=item.explanation,
                    revision=1,
                    topic_title=topic.title if topic else None,
                    topic_start_page=topic.start_page if topic else None,
                    topic_end_page=topic.end_page if topic else None,
                )
                sources = [prepared.fragments[number - 1] for number in item.sources]
                ids.add(self._questions.add(question, sources))
        except IntegrityError as error:
            if getattr(error.orig, "sqlstate", None) != _FOREIGN_KEY_VIOLATION:
                raise
            raise NotFoundError(DOCUMENT_NOT_FOUND_MESSAGE) from None
        logger.info(
            "practice questions generated document=%s count=%d duplicates=%d",
            scope.document_id,
            len(ids),
            duplicates,
        )
        views = [view for view in self._views(scope, self._all(scope)) if view.id in ids]
        return Stored(views, duplicates, over)

    def for_document(self, scope: Scope) -> PracticeQuestionList:
        """The bank of one document and the topics it can be generated from."""
        self._require_document(scope)
        topics = self._questions.topics(
            teacher_id=scope.teacher_id,
            subject_id=scope.subject_id,
            document_id=scope.document_id,
        )
        return PracticeQuestionList(
            items=self._views(scope, self._all(scope)),
            topics=[
                PracticeTopicOption(id=i, title=title, start_page=start, end_page=end)
                for i, title, start, end in topics
            ],
        )

    def _all(self, scope: Scope) -> Sequence[PracticeQuestion]:
        return self._questions.of_document(
            teacher_id=scope.teacher_id,
            subject_id=scope.subject_id,
            document_id=scope.document_id,
        )

    def _current(
        self, teacher_id: uuid.UUID, subject_id: uuid.UUID, question_id: uuid.UUID, revision: int
    ) -> PracticeQuestion:
        question = self._questions.locked(
            teacher_id=teacher_id, subject_id=subject_id, question_id=question_id
        )
        if question is None:
            raise NotFoundError(QUESTION_NOT_FOUND_MESSAGE)
        if question.revision != revision:
            raise PracticeConflictError("stale")
        return question

    def edit(
        self,
        teacher_id: uuid.UUID,
        subject_id: uuid.UUID,
        question_id: uuid.UUID,
        edit: PracticeQuestionEdit,
    ) -> PracticeQuestionView:
        """Replace the text of a question. It goes back to draft: the new text is not reviewed."""
        question = self._current(teacher_id, subject_id, question_id, edit.revision)
        question.text = edit.text
        question.options = edit.options
        question.correct_option = edit.correct_option
        question.explanation = edit.explanation
        question.state = QuestionState.DRAFT.value
        return self._touched(teacher_id, question)

    def set_state(
        self,
        teacher_id: uuid.UUID,
        subject_id: uuid.UUID,
        question_id: uuid.UUID,
        revision: int,
        state: QuestionState,
    ) -> PracticeQuestionView:
        question = self._current(teacher_id, subject_id, question_id, revision)
        if question.state == state.value:
            return self._view_of(teacher_id, question)
        question.state = state.value
        return self._touched(teacher_id, question)

    def delete(
        self,
        teacher_id: uuid.UUID,
        subject_id: uuid.UUID,
        question_id: uuid.UUID,
        revision: int,
    ) -> None:
        question = self._current(teacher_id, subject_id, question_id, revision)
        self._questions.delete(question)
        logger.info("practice question deleted question=%s", question_id)

    def _touched(self, teacher_id: uuid.UUID, question: PracticeQuestion) -> PracticeQuestionView:
        question.revision = question.revision + 1
        question.updated_at = func.now()
        self._questions.save()
        view = self._view_of(teacher_id, question)
        logger.info(
            "practice question changed question=%s revision=%d state=%s",
            view.id,
            view.revision,
            view.state,
        )
        return view

    def _view_of(self, teacher_id: uuid.UUID, question: PracticeQuestion) -> PracticeQuestionView:
        scope = Scope(teacher_id, question.subject_id, question.document_id)
        return next(v for v in self._views(scope, self._all(scope)) if v.id == question.id)

    def _views(
        self, scope: Scope, questions: Sequence[PracticeQuestion]
    ) -> list[PracticeQuestionView]:
        sources = self._questions.sources(
            subject_id=scope.subject_id, question_ids=[q.id for q in questions]
        )
        return [_view(q, sources.get(q.id, [])) for q in questions]


def _view(
    question: PracticeQuestion, sources: Sequence[tuple[int | None, str]]
) -> PracticeQuestionView:
    topic = None
    if (
        question.topic_title is not None
        and question.topic_start_page is not None
        and question.topic_end_page is not None
    ):
        topic = PracticeQuestionTopic(
            title=question.topic_title,
            start_page=question.topic_start_page,
            end_page=question.topic_end_page,
        )
    return PracticeQuestionView(
        id=question.id,
        document_id=question.document_id,
        state=cast(Literal["draft", "published"], question.state),
        text=question.text,
        options=list(question.options),
        correct_option=question.correct_option,
        explanation=question.explanation,
        revision=question.revision,
        topic=topic,
        sources=[PracticeSourceView(page_number=page, snippet=text) for page, text in sources],
        created_at=question.created_at,
        updated_at=question.updated_at,
    )
