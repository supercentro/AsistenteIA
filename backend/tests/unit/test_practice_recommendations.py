"""Fixed rules of what to practise next (change `adaptive-learning-recommendations`).

Pure functions: no database, no model. Fictitious data only.
"""

import uuid
from datetime import UTC, datetime, timedelta

from app.services.practice_progress import StoredAnswer, TopicFigures, progress
from app.services.practice_recommendations import (
    MAX_ITEMS,
    DocumentCoverage,
    recommend,
)

DOC_A = uuid.UUID(int=1)
DOC_B = uuid.UUID(int=2)
DOC_C = uuid.UUID(int=3)
T0 = datetime(2026, 12, 1, tzinfo=UTC)


def answers(
    document: uuid.UUID, filename: str, title: str | None, results: list[bool]
) -> list[StoredAnswer]:
    return [
        StoredAnswer(
            question_id=uuid.uuid4(),
            document_id=document,
            filename=filename,
            topic_title=title,
            is_correct=ok,
            created_at=T0 + timedelta(minutes=n),
            attempt_id=uuid.UUID(int=100 + n),
        )
        for n, ok in enumerate(results)
    ]


def topics_of(*groups: list[StoredAnswer]) -> list[TopicFigures]:
    return progress([a for group in groups for a in group]).topics


def coverage(
    document: uuid.UUID, filename: str, published: int, answered: int, practised: bool = True
) -> DocumentCoverage:
    return DocumentCoverage(document, filename, published, answered, practised)


def finished(*documents: uuid.UUID) -> list[DocumentCoverage]:
    """Documents that still have published questions, all of them already answered."""
    return [coverage(doc, f"{'abc'[doc.int - 1]}.pdf", 5, 5) for doc in documents]


# ---- no saved practice ------------------------------------------------------------------------


def test_nothing_is_recommended_without_saved_attempts() -> None:
    items, total = recommend([], [coverage(DOC_A, "a.pdf", 5, 0, practised=False)], attempts=0)

    assert items == [] and total == 0


# ---- reinforce and look -----------------------------------------------------------------------


def test_a_topic_with_three_answers_and_half_wrong_is_to_reinforce() -> None:
    topics = topics_of(answers(DOC_A, "a.pdf", "Keys", [False, False, True]))

    items, total = recommend(topics, finished(DOC_A, DOC_B, DOC_C), attempts=1)

    assert total == 1
    only = items[0]
    assert (only.kind, only.title, only.answered, only.correct, only.few) == (
        "reinforce",
        "Keys",
        3,
        1,
        False,
    )
    assert only.published is None


def test_exactly_half_wrong_reaches_the_bar() -> None:
    topics = topics_of(answers(DOC_A, "a.pdf", "Keys", [False, True, True, False]))

    assert recommend(topics, finished(DOC_A, DOC_B, DOC_C), attempts=1)[0][0].kind == "reinforce"


def test_a_corrected_question_counts_as_right() -> None:
    wrong_then_right = [
        StoredAnswer(
            uuid.UUID(int=9),
            DOC_A,
            "a.pdf",
            "Keys",
            ok,
            T0 + timedelta(minutes=n),
            uuid.UUID(int=n),
        )
        for n, ok in enumerate([False, True])
    ]
    topics = topics_of(wrong_then_right, answers(DOC_A, "a.pdf", "Keys", [True, True]))

    assert recommend(topics, finished(DOC_A, DOC_B, DOC_C), attempts=2) == ([], 0)


def test_a_small_sample_is_to_look_and_marked_few() -> None:
    topics = topics_of(answers(DOC_A, "a.pdf", "Keys", [False]))

    item = recommend(topics, finished(DOC_A, DOC_B, DOC_C), attempts=1)[0][0]

    assert (item.kind, item.few) == ("look", True)


def test_mostly_right_is_to_look_and_not_few() -> None:
    topics = topics_of(answers(DOC_A, "a.pdf", "Keys", [False, True, True]))

    item = recommend(topics, finished(DOC_A, DOC_B, DOC_C), attempts=1)[0][0]

    assert (item.kind, item.few) == ("look", False)


def test_a_topic_with_nothing_wrong_is_not_recommended() -> None:
    topics = topics_of(answers(DOC_A, "a.pdf", "Keys", [True, True, True]))

    assert recommend(topics, finished(DOC_A, DOC_B, DOC_C), attempts=1) == ([], 0)


def test_a_topic_without_title_is_kept_and_listed() -> None:
    topics = topics_of(answers(DOC_A, "a.pdf", None, [False]))

    assert recommend(topics, finished(DOC_A, DOC_B, DOC_C), attempts=1)[0][0].title is None


# ---- continue and start -----------------------------------------------------------------------


def test_a_practised_document_with_questions_left_is_to_continue() -> None:
    item = recommend([], [coverage(DOC_A, "a.pdf", 10, 4)], attempts=1)[0][0]

    assert (item.kind, item.answered, item.published, item.correct) == ("continue", 4, 10, None)


def test_an_untouched_document_is_to_start_when_something_was_saved_elsewhere() -> None:
    item = recommend([], [coverage(DOC_B, "b.pdf", 6, 0, practised=False)], attempts=1)[0][0]

    assert (item.kind, item.answered, item.published) == ("start", 0, 6)


def test_everything_answered_is_not_recommended() -> None:
    assert recommend([], [coverage(DOC_A, "a.pdf", 5, 5)], attempts=1) == ([], 0)


def test_a_document_without_published_questions_is_never_recommended() -> None:
    documents = [
        coverage(DOC_A, "a.pdf", 0, 0),
        coverage(DOC_B, "b.pdf", 0, 0, practised=False),
    ]

    assert recommend([], documents, attempts=1) == ([], 0)


def test_a_document_practised_but_answered_at_old_revisions_is_to_continue_not_to_start() -> None:
    item = recommend([], [coverage(DOC_A, "a.pdf", 3, 0, practised=True)], attempts=1)[0][0]

    assert item.kind == "continue"


def test_a_topic_whose_document_has_no_published_question_is_not_recommended() -> None:
    topics = topics_of(answers(DOC_A, "a.pdf", "Gone", [False, False, False]))

    assert recommend(topics, [], attempts=1) == ([], 0)
    assert recommend(topics, [coverage(DOC_A, "a.pdf", 0, 0)], attempts=1) == ([], 0)


# ---- order and bound --------------------------------------------------------------------------


def test_the_order_is_by_kind_then_the_lower_share_right() -> None:
    topics = topics_of(
        answers(DOC_A, "a.pdf", "Mostly right", [False, True, True]),
        answers(DOC_B, "b.pdf", "Mostly wrong", [False, False, True]),
        answers(DOC_C, "c.pdf", "Few", [False]),
    )
    documents = [
        coverage(DOC_A, "a.pdf", 10, 5),
        coverage(DOC_B, "b.pdf", 4, 0, practised=False),
        *finished(DOC_C),
    ]

    items, total = recommend(topics, documents, attempts=3)

    assert [(i.kind, i.title or i.filename) for i in items] == [
        ("reinforce", "Mostly wrong"),
        ("look", "Few"),
        ("look", "Mostly right"),
        ("continue", "a.pdf"),
        ("start", "b.pdf"),
    ]
    assert total == 5


def test_continue_puts_the_document_with_more_left_first() -> None:
    documents = [coverage(DOC_A, "a.pdf", 10, 8), coverage(DOC_B, "b.pdf", 10, 1)]

    items, _ = recommend([], documents, attempts=1)

    assert [i.filename for i in items] == ["b.pdf", "a.pdf"]


def test_ties_are_broken_by_name_then_title_then_identifier() -> None:
    topics = topics_of(
        answers(DOC_B, "b.pdf", "Z", [False]),
        answers(DOC_A, "a.pdf", "Y", [False]),
        answers(DOC_A, "a.pdf", "X", [False]),
    )

    items, _ = recommend(topics, finished(DOC_A, DOC_B, DOC_C), attempts=1)

    assert [(i.filename, i.title) for i in items] == [
        ("a.pdf", "X"),
        ("a.pdf", "Y"),
        ("b.pdf", "Z"),
    ]


def test_the_same_data_gives_the_same_list_in_any_input_order() -> None:
    topics = topics_of(
        answers(DOC_A, "a.pdf", "X", [False]),
        answers(DOC_B, "b.pdf", "Y", [False]),
    )
    documents = [coverage(DOC_C, "c.pdf", 3, 1), coverage(DOC_A, "a.pdf", 3, 1), *finished(DOC_B)]

    forward = recommend(topics, documents, attempts=1)
    backward = recommend(list(reversed(topics)), list(reversed(documents)), attempts=1)

    assert forward == backward


def test_at_most_five_are_returned_with_the_total_found() -> None:
    documents = [coverage(uuid.UUID(int=10 + n), f"d{n}.pdf", 10, n) for n in range(8)]

    items, total = recommend([], documents, attempts=1)

    assert len(items) == MAX_ITEMS == 5
    assert total == 8
    assert [i.filename for i in items] == ["d0.pdf", "d1.pdf", "d2.pdf", "d3.pdf", "d4.pdf"]
