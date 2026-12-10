"""The golden set `v0.3-draft` (change `rag-retrieval-quality`, closed without adoption).

It lives apart from the historical set, which stays the default of the harness, so that the
76-case baseline keeps its cases and its digest. The new cases are pending the owner's review.
"""

from collections import Counter
from pathlib import Path

import pytest

from tests.evaluation.__main__ import DEFAULT_SET
from tests.evaluation.cases import GoldenSetError, load_golden_set
from tests.unit.test_evaluation_cases import answerable, make_set

V03 = DEFAULT_SET.parent / "golden_set_v0_3"
HISTORY = [
    {"role": "user", "content": "previa"},
    {"role": "assistant", "content": "respuesta [1]"},
]


def test_the_default_set_of_the_harness_is_still_the_historical_one() -> None:
    golden = load_golden_set(DEFAULT_SET)

    assert DEFAULT_SET.name == "golden_set"
    assert golden.version == "v0.2-draft"
    assert len(golden.cases) == 76
    assert all(case.split is None for case in golden.cases)


def test_the_new_set_contains_the_historical_cases_unchanged_and_the_same_corpus() -> None:
    old, new = load_golden_set(DEFAULT_SET), load_golden_set(V03)

    assert new.version == "v0.3-draft"
    assert len(new.cases) == 154
    assert new.cases[:76] == old.cases
    assert [(d.filename, d.payload) for d in new.documents] == [
        (d.filename, d.payload) for d in old.documents
    ]


def test_the_new_cases_never_reach_a_model_and_keep_their_split() -> None:
    added = load_golden_set(V03).cases[76:]

    assert not any(case.model for case in added)
    assert Counter((case.kind, case.split) for case in added) == {
        ("follow_up", "dev"): 8,
        ("follow_up", "held_out"): 24,
        ("follow_up", "limits"): 8,
        ("independent_after_unrelated", "dev"): 8,
        ("independent_after_unrelated", "held_out"): 12,
        ("independent_after_unrelated", "limits"): 1,
        ("unanswerable_with_history", "dev"): 6,
        ("unanswerable_with_history", "held_out"): 10,
        ("unanswerable_with_history", "limits"): 1,
    }


def test_the_readme_says_the_new_cases_are_pending_review_and_fictitious() -> None:
    readme = (V03 / "README.md").read_text(encoding="utf-8").lower()

    assert "pending the owner's review" in readme
    assert "fictitious" in readme


def test_a_new_kind_needs_a_split(tmp_path: Path) -> None:
    case = answerable("sin-parte", kind="independent_after_unrelated", history=HISTORY)

    with pytest.raises(GoldenSetError, match="sin-parte"):
        load_golden_set(make_set(tmp_path, [case]))


def test_a_new_kind_needs_a_history(tmp_path: Path) -> None:
    case = answerable("sin-historia", kind="independent_after_unrelated", split="dev")

    with pytest.raises(GoldenSetError, match="sin-historia"):
        load_golden_set(make_set(tmp_path, [case]))
