"""Evolution of saved practice (change `student-learning-progress`): pure rules, no database."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.services.practice_evolution import (
    MIN_ATTEMPTS_FOR_CHANGE,
    EvolutionAnswer,
    change_in_points,
    evolution,
)
from app.services.practice_progress import StoredAnswer, progress

START = datetime(2026, 12, 15, tzinfo=UTC)
DOC = uuid.UUID(int=1)


def answer(attempt: int, question: int, correct: bool) -> EvolutionAnswer:
    return EvolutionAnswer(
        attempt_id=uuid.UUID(int=1000 + attempt),
        created_at=START + timedelta(minutes=attempt),
        question_id=uuid.UUID(int=100 + question),
        is_correct=correct,
    )


def test_nothing_saved_is_an_empty_series() -> None:
    assert evolution([]) == []


def test_each_attempt_has_its_session_and_its_cumulative_result() -> None:
    points = evolution(
        [
            answer(1, 1, True),
            answer(1, 2, False),
            answer(2, 3, True),
            answer(2, 4, True),
        ]
    )

    assert [(p.answered, p.correct, p.session_percent) for p in points] == [(2, 1, 50), (2, 2, 100)]
    assert [
        (p.cumulative_answered, p.cumulative_correct, p.cumulative_percent) for p in points
    ] == [
        (2, 1, 50),
        (4, 3, 75),
    ]


def test_a_question_wrong_then_right_counts_once_and_changes_the_cumulative_result() -> None:
    points = evolution([answer(1, 1, False), answer(2, 1, True)])

    assert [(p.cumulative_answered, p.cumulative_correct) for p in points] == [(1, 0), (1, 1)]
    assert [p.session_percent for p in points] == [0, 100]


def test_a_question_right_then_wrong_counts_its_latest_answer() -> None:
    points = evolution([answer(1, 1, True), answer(2, 1, False)])

    assert [p.cumulative_percent for p in points] == [100, 0]


def test_points_follow_time_whatever_the_order_of_the_rows() -> None:
    rows = [answer(3, 1, True), answer(1, 1, False), answer(2, 2, True)]

    points = evolution(rows)

    assert [p.created_at for p in points] == sorted(p.created_at for p in points)
    assert [p.cumulative_percent for p in points] == [0, 50, 100]


def test_attempts_at_the_same_instant_are_ordered_by_identifier() -> None:
    first = EvolutionAnswer(uuid.UUID(int=1), START, uuid.UUID(int=7), False)
    second = EvolutionAnswer(uuid.UUID(int=2), START, uuid.UUID(int=7), True)

    assert [p.cumulative_percent for p in evolution([second, first])] == [0, 100]


def test_the_last_point_equals_the_cumulative_figure_of_practice_assessment() -> None:
    rows = [
        answer(1, 1, False),
        answer(1, 2, True),
        answer(2, 1, True),
        answer(2, 3, False),
        answer(3, 4, True),
    ]
    stored = [
        StoredAnswer(
            question_id=r.question_id,
            document_id=DOC,
            filename="apunte.pdf",
            topic_title=None,
            is_correct=r.is_correct,
            created_at=r.created_at,
            attempt_id=r.attempt_id,
        )
        for r in rows
    ]

    last = evolution(rows)[-1]
    figures = progress(stored)

    assert (last.cumulative_answered, last.cumulative_correct, last.cumulative_percent) == (
        figures.answered,
        figures.correct,
        figures.percent,
    )


def test_percentages_round_halves_up() -> None:
    points = evolution([answer(1, n, n == 1) for n in range(1, 4)])  # 1 right of 3

    assert points[0].session_percent == 33
    points = evolution([answer(1, n, n < 3) for n in range(1, 4)])  # 2 right of 3

    assert points[0].session_percent == 67


def test_minimum_attempts_for_a_change_is_three() -> None:
    assert MIN_ATTEMPTS_FOR_CHANGE == 3


@pytest.mark.parametrize("attempts", [0, 1, 2])
def test_no_change_is_stated_with_fewer_than_three_attempts(attempts: int) -> None:
    rows = [answer(n, n, True) for n in range(1, attempts + 1)]

    assert change_in_points(evolution(rows)) is None


def test_the_change_is_the_difference_between_first_and_latest_cumulative_result() -> None:
    # Attempt 1: 1 of 2 right (50). Attempt 2: adds 2 right (3 of 4 = 75). Attempt 3: 5 of 6 (83).
    rows = [
        answer(1, 1, True),
        answer(1, 2, False),
        answer(2, 3, True),
        answer(2, 4, True),
        answer(3, 5, True),
        answer(3, 6, True),
    ]

    assert change_in_points(evolution(rows)) == 83 - 50


def test_a_fall_is_a_negative_number_of_points() -> None:
    rows = [
        answer(1, 1, True),
        answer(2, 2, False),
        answer(3, 3, False),
    ]

    assert change_in_points(evolution(rows)) == 33 - 100


def test_a_flat_series_is_zero_points_not_missing() -> None:
    rows = [answer(1, 1, True), answer(2, 2, False), answer(3, 3, True), answer(4, 4, False)]

    # 100, 50, 67, 50: first 100 and latest 50.
    assert change_in_points(evolution(rows)) == -50
    flat = [answer(1, 1, True), answer(2, 2, True), answer(3, 3, True)]
    assert change_in_points(evolution(flat)) == 0
