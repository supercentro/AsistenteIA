"""Figures of saved practice (change `practice-assessment`): pure rules, no database."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.services.practice_progress import StoredAnswer, percent, progress

DOC = uuid.UUID(int=1)
START = datetime(2026, 12, 14, tzinfo=UTC)


def answer(
    question: int, correct: bool, *, at: int = 0, topic: str | None = "Keys"
) -> StoredAnswer:
    return StoredAnswer(
        question_id=uuid.UUID(int=100 + question),
        document_id=DOC,
        filename="apunte.pdf",
        topic_title=topic,
        is_correct=correct,
        created_at=START + timedelta(minutes=at),
        attempt_id=uuid.UUID(int=at + 1),
    )


@pytest.mark.parametrize(
    ("correct", "answered", "expected"),
    [(2, 3, 67), (1, 3, 33), (1, 8, 13), (0, 5, 0), (4, 4, 100)],
)
def test_percent_rounds_half_up(correct: int, answered: int, expected: int) -> None:
    assert percent(correct, answered) == expected


def test_a_repeated_question_counts_once_with_its_latest_answer() -> None:
    result = progress([answer(1, True, at=2), answer(1, False, at=1)])

    assert (result.answered, result.correct, result.percent) == (1, 1, 100)


def test_nothing_saved_gives_no_percentage() -> None:
    result = progress([])

    assert (result.answered, result.correct, result.percent, result.topics) == (0, 0, None, [])


@pytest.mark.parametrize(
    ("results", "suggestion", "few"),
    [
        ([False], "look", True),
        ([False, False], "look", True),
        ([False, False, True], "reinforce", False),
        ([False, True, True], "look", False),
        ([False, False, True, True], "reinforce", False),
        ([True, True, True], "none", False),
        ([True], "none", True),
    ],
)
def test_the_suggestion_follows_the_fixed_thresholds(
    results: list[bool], suggestion: str, few: bool
) -> None:
    topic = progress([answer(i, ok) for i, ok in enumerate(results)]).topics[0]

    assert (topic.suggestion, topic.few) == (suggestion, few)


def test_topics_group_by_document_and_title_with_the_untitled_last() -> None:
    result = progress(
        [answer(1, True, topic=None), answer(2, False), answer(3, True, topic="Joins")]
    )

    assert [t.title for t in result.topics] == ["Joins", "Keys", None]
    assert (result.answered, result.correct) == (3, 2)
