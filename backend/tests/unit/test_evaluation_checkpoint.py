"""The answers already paid for (change `rag-evaluation-pipeline`)."""

from pathlib import Path

import pytest

from tests.evaluation.checkpoint import Checkpoint
from tests.evaluation.safety import HarnessRefusedError

MADE_BY = {"revision": "abc", "model": "m"}


def test_an_answer_is_kept_and_read_back(tmp_path: Path) -> None:
    first = Checkpoint(tmp_path / "a.json", MADE_BY)
    assert first.get("one", ["block"]) is None

    first.put("one", ["block"], "the answer")

    assert Checkpoint(tmp_path / "a.json", MADE_BY).get("one", ["block"]) == "the answer"


def test_the_file_exists_before_any_answer(tmp_path: Path) -> None:
    Checkpoint(tmp_path / "a.json", MADE_BY)

    assert (tmp_path / "a.json").exists()


@pytest.mark.parametrize("change", [{"revision": "other"}, {"model": "other"}])
def test_another_fingerprint_is_refused(tmp_path: Path, change: dict[str, str]) -> None:
    Checkpoint(tmp_path / "a.json", MADE_BY)

    with pytest.raises(HarnessRefusedError, match=next(iter(change))):
        Checkpoint(tmp_path / "a.json", MADE_BY | change)


@pytest.mark.parametrize("content", ["", "{", "[]", '{"made_by": {}}'])
def test_a_damaged_file_is_refused_not_restarted(tmp_path: Path, content: str) -> None:
    (tmp_path / "a.json").write_text(content, encoding="utf-8")

    with pytest.raises(HarnessRefusedError):
        Checkpoint(tmp_path / "a.json", MADE_BY)


def test_another_retrieved_context_is_refused(tmp_path: Path) -> None:
    checkpoint = Checkpoint(tmp_path / "a.json", MADE_BY)
    checkpoint.put("one", ["block"], "the answer")

    with pytest.raises(HarnessRefusedError, match="one"):
        checkpoint.get("one", ["another block"])
