"""Whether what the judge answered can support a score.

The library returns 0.0 (a number) for empty outputs, so the intermediate outputs are checked: one
`OutputCheck` per metric of a case, fed with every structured output in order.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from tests.evaluation.safety import HarnessRefusedError


class UnusableOutputError(HarnessRefusedError):
    """The judge's output cannot support a score."""


def _text(value: object) -> bool:
    return isinstance(value, str) and any(char.isalnum() for char in value)


def _flag(value: object) -> bool:
    return isinstance(value, int) and value in (0, 1)


class OutputCheck:
    def __init__(self) -> None:
        self._to_judge: int | None = None

    def __call__(self, output: Mapping[str, Any]) -> None:
        if "question" in output:
            if not (_text(output["question"]) and _flag(output.get("noncommittal"))):
                raise UnusableOutputError("no usable question")
            return
        items = output.get("claims", output.get("statements"))
        if not isinstance(items, list) or not items:
            raise UnusableOutputError("nothing to judge or no verdicts")
        if all(_text(item) for item in items):
            self._to_judge = len(items)
            return
        if len(items) != self._to_judge or not all(
            isinstance(item, Mapping) and _flag(item.get("verdict")) for item in items
        ):
            raise UnusableOutputError("the verdicts do not match what was judged")
        self._to_judge = None


def covered(found: Sequence[bool]) -> float:
    """Share of the claims of the reference that the answer states."""
    if not len(found):
        raise UnusableOutputError("no claim of the reference to look for")
    return sum(bool(item) for item in found) / len(found)
