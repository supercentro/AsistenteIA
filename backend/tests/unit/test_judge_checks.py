from typing import Any

import pytest

from tests.evaluation.judge.checks import OutputCheck, UnusableOutputError, covered


def verdicts(*values: object) -> dict[str, Any]:
    return {"statements": [{"statement": "s", "reason": "r", "verdict": v} for v in values]}


def test_a_complete_exchange_is_accepted() -> None:
    check = OutputCheck()
    check({"statements": ["a", "b"]})
    check(verdicts(1, 0))
    check({"claims": ["a"]})
    check(verdicts(0))
    check({"question": "q", "noncommittal": 1})


@pytest.mark.parametrize(
    "outputs",
    [
        [{"statements": []}],
        [{"claims": []}],
        [{"claims": [" "]}],
        [{"claims": ["."]}],
        [{"question": "??", "noncommittal": 0}],
        [{"question": "", "noncommittal": 0}],
        [{"question": "q", "noncommittal": 3}],
        [{"statements": ["a", "b"]}, verdicts(1)],
        [{"claims": ["a"]}, verdicts(1, 1)],
        [{"claims": ["a"]}, verdicts()],
        [{"claims": ["a"]}, verdicts(7)],
        [verdicts(1)],
        [{}],
    ],
)
def test_an_empty_or_inconsistent_output_is_unusable(outputs: list[dict[str, Any]]) -> None:
    check = OutputCheck()
    with pytest.raises(UnusableOutputError):
        for output in outputs:
            check(output)


@pytest.mark.parametrize(
    ("found", "share"), [([True, True], 1.0), ([True, False], 0.5), ([False], 0.0)]
)
def test_coverage_is_the_share_of_reference_claims_found(found: list[bool], share: float) -> None:
    assert covered(found) == share


def test_a_reference_without_claims_has_no_coverage() -> None:
    with pytest.raises(UnusableOutputError):
        covered([])
