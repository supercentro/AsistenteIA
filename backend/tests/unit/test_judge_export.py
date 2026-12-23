"""Scoring input from a stored report: nothing is sent that cannot be reproduced (no model)."""

import json
import uuid
from pathlib import Path
from typing import Any

import pytest

from app.repositories.chunk_repository import ScoredChunk
from tests.evaluation.cases import golden_set_digest, load_golden_set
from tests.evaluation.judge.export import export
from tests.evaluation.judge.references import References
from tests.evaluation.safety import HarnessRefusedError

GOLDEN = load_golden_set(Path(__file__).resolve().parents[1] / "evaluation" / "golden_set")
CASE = next(c for c in GOLDEN.cases if c.id == "ans-ia01")
REFS = References("v1", {"ans-ia01": ("approved", "ref")})


def chunk(content: str, filename: str = "ia-unidad-1.md") -> ScoredChunk:
    return ScoredChunk(uuid.uuid4(), uuid.uuid4(), filename, 0, None, content, 0.9)


GOOD = chunk(CASE.expected.sources[0].passage_contains + " y mas texto.")


def stored(tmp_path: Path, **more: Any) -> Path:
    answer = {
        "case_id": "ans-ia01",
        "kind": "answerable",
        "question": CASE.question,
        "answer": "Respuesta [1].",
        "markers": [1],
        "cited_ranks": [1],
        "cited_files": ["ia-unidad-1.md"],
        "fallback": False,
    }
    body: dict[str, Any] = {
        "header": {
            "golden_set_digest": golden_set_digest(GOLDEN.root),
            "golden_set_version": GOLDEN.version,
            "model": "gen",
            "revision": "abc",
            "embedder": "local",
        },
        "answers": [answer],
        "attribution": {},
        "rows": [],
        "unsupported_cases": [],
        "stale_cases": [],
        "fallback_cases": [],
    }
    body.update(more)
    path = tmp_path / "report.json"
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


def test_a_reproduced_answer_is_exported_with_its_blocks(tmp_path: Path) -> None:
    result = export(stored(tmp_path), GOLDEN, lambda: {"ans-ia01": [GOOD]}, REFS)
    assert [c.case_id for c in result.cases] == ["ans-ia01"]
    assert result.cases[0].blocks == [GOOD.content]
    assert result.cases[0].reference == "ref"
    assert result.excluded == []


def test_a_different_golden_set_digest_stops_before_rebuilding(tmp_path: Path) -> None:
    path = stored(tmp_path)
    body = json.loads(path.read_text(encoding="utf-8"))
    body["header"]["golden_set_digest"] = "0" * 64
    path.write_text(json.dumps(body), encoding="utf-8")

    def rebuild() -> dict[str, list[ScoredChunk]]:
        raise AssertionError("must not rebuild")

    with pytest.raises(HarnessRefusedError, match="digest"):
        export(path, GOLDEN, rebuild, REFS)


@pytest.mark.parametrize(
    ("blocks", "reason"),
    [
        ([], "no retrieved block"),
        ([chunk("otro texto", "bd-unidad-1.md")], "not reproduced: the cited files differ"),
    ],
)
def test_an_answer_that_cannot_be_reproduced_is_excluded_with_the_reason(
    tmp_path: Path, blocks: list[ScoredChunk], reason: str
) -> None:
    result = export(stored(tmp_path), GOLDEN, lambda: {"ans-ia01": blocks}, REFS)
    assert result.cases == []
    assert result.excluded == [{"case_id": "ans-ia01", "reason": reason}]


def test_a_failed_rebuild_reports_only_the_error_type(tmp_path: Path) -> None:
    def rebuild() -> dict[str, list[ScoredChunk]]:
        raise OSError("postgresql://user:hunter2@host/db")

    with pytest.raises(HarnessRefusedError) as refusal:
        export(stored(tmp_path), GOLDEN, rebuild, REFS)
    assert "OSError" in str(refusal.value) and "hunter2" not in str(refusal.value)


def test_the_note_of_partial_material_coverage_travels_with_the_case(tmp_path: Path) -> None:
    source = stored(tmp_path)
    case_id = json.loads(source.read_text(encoding="utf-8"))["answers"][0]["case_id"]
    refs = References("v1", {case_id: ("approved", "uno")}, material_notes={case_id: "Partly."})
    data = export(source, GOLDEN, lambda: {case_id: [GOOD]}, refs)
    assert [case.material_note for case in data.cases] == ["Partly."]
