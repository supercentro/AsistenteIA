"""The answers already obtained, kept one by one so that a cut run never asks them again.

An answer is bound to the run that asked for it (the fingerprint) and to the blocks it saw. A file
that cannot be trusted refuses the run: starting again silently would pay twice and would let the
operator choose among answers.
"""

import hashlib
import json
import os
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.evaluation.safety import HarnessRefusedError


def _digest(blocks: Sequence[str]) -> str:
    return hashlib.sha256(json.dumps(list(blocks)).encode("utf-8")).hexdigest()


class Checkpoint:
    def __init__(self, path: Path, made_by: Mapping[str, str]) -> None:
        self._path = path
        self._made_by = dict(made_by)
        self._answers: dict[str, dict[str, str]] = {}
        if not path.exists():
            self._write()  # before the first request: a missing file then means "never started"
            return
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
            recorded = dict(body["made_by"])
            self._answers = {
                str(case_id): {"context": str(item["context"]), "answer": str(item["answer"])}
                for case_id, item in body["answers"].items()
            }
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            raise HarnessRefusedError(
                f"the answers checkpoint {path.name!r} cannot be read"
            ) from None
        different = sorted(
            name
            for name in recorded.keys() | self._made_by.keys()
            if recorded.get(name) != self._made_by.get(name)
        )
        if different:
            raise HarnessRefusedError(f"cannot resume the answers: {', '.join(different)} differs")

    def get(self, case_id: str, blocks: Sequence[str]) -> str | None:
        found = self._answers.get(case_id)
        if found is None:
            return None
        if found["context"] != _digest(blocks):
            raise HarnessRefusedError(f"cannot resume: the blocks of {case_id} changed")
        return found["answer"]

    def put(self, case_id: str, blocks: Sequence[str], answer: str) -> None:
        self._answers[case_id] = {"context": _digest(blocks), "answer": answer}
        self._write()

    def _write(self) -> None:
        body = {"made_by": self._made_by, "answers": self._answers}
        partial = self._path.with_name(f"{self._path.name}.partial")
        try:
            partial.write_text(json.dumps(body, indent=1, ensure_ascii=False), encoding="utf-8")
            os.replace(partial, self._path)
        except OSError:
            raise HarnessRefusedError("the answers checkpoint cannot be written") from None
