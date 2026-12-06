"""`prepare` end to end on the fixture: rebuilt blocks, checks, packets, stops (design D2)."""

import tempfile
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from app.rag.embedder import FakeEmbedder
from tests.evaluation.cases import golden_set_digest, load_golden_set
from tests.evaluation.source_review.evidence import RunEvidence
from tests.evaluation.source_review.packets import PREAMBLE
from tests.evaluation.source_review.prepare import (
    PrepareStoppedError,
    prepare,
    refuse_inside_repository,
    write_outputs,
)
from tests.integration import test_evaluation_harness as harness
from tests.integration.helpers import build_settings

golden_dir = harness.golden_dir  # the fixture of the harness tests, reused


def stored_run(golden_dir: Path, records: list[dict[str, Any]]) -> RunEvidence:
    header = {"golden_set_digest": golden_set_digest(golden_dir), "top_k": 5, "threshold": 0.1}
    return RunEvidence("brief", "brief.json", "0" * 64, header, records, [], [], [])


def record(
    case_id: str, kind: str, rank: int, filename: str, markers: list[int] | None = None
) -> dict[str, Any]:
    marks = [rank] if markers is None else markers
    return {
        "case_id": case_id,
        "kind": kind,
        "question": "q",
        "answer": f"Dice algo [{rank}].",
        "markers": marks,
        "cited_ranks": [rank],
        "cited_files": [filename],
        "fallback": False,
    }


def go(url: str, golden_dir: Path, records: list[dict[str, Any]]) -> Any:
    settings = build_settings(url, chat_top_k=5, chat_relevance_threshold=0.1)
    return prepare(
        [stored_run(golden_dir, records)],
        load_golden_set(golden_dir),
        url,
        settings,
        FakeEmbedder(),
        seed=5,
        controls_per_kind=0,
        skip_historical_checks=True,
    )


def test_a_preparation_rebuilds_checks_and_writes_identical_packets(
    clean_db: str,
    golden_dir: Path,
    tmp_path: Path,
) -> None:
    prepared = go(clean_db, golden_dir, [record("a1", "answerable", 1, "plantas.md")])

    assert prepared.summary["pairs"] == 1
    assert prepared.summary["reproducible_pairs"] == 1
    assert prepared.packets_text.startswith(PREAMBLE)
    assert "fotosintesis" in prepared.packets_text
    again = go(clean_db, golden_dir, [record("a1", "answerable", 1, "plantas.md")])
    assert again.packets_text == prepared.packets_text

    written = write_outputs(prepared, tmp_path / "out", "p" * 64)
    names = {p.name for p in written}
    assert {"packets.txt", "packets.json", "mapping.json", "prepare-report.json"} <= names
    assert "accepted" not in (tmp_path / "out/packets/packets.json").read_text(encoding="utf-8")


def test_a_run_that_the_rebuilt_context_does_not_reproduce_stops_the_preparation(
    clean_db: str,
    golden_dir: Path,
) -> None:
    wrong = record("a1", "answerable", 1, "luz.txt")  # the stored file is not the rebuilt one

    with pytest.raises(PrepareStoppedError, match="not reproducible"):
        go(clean_db, golden_dir, [wrong])


def test_a_digest_of_another_golden_set_stops_the_preparation(
    clean_db: str, golden_dir: Path
) -> None:
    run = replace(stored_run(golden_dir, []), header={"golden_set_digest": "0" * 64})
    settings = build_settings(clean_db, chat_top_k=5, chat_relevance_threshold=0.1)

    with pytest.raises(PrepareStoppedError, match="digest"):
        prepare(
            [run],
            load_golden_set(golden_dir),
            clean_db,
            settings,
            FakeEmbedder(),
            seed=1,
            controls_per_kind=0,
            skip_historical_checks=True,
        )


def test_the_output_folder_must_be_outside_the_repository() -> None:
    with pytest.raises(PrepareStoppedError, match="outside the repository"):
        refuse_inside_repository(Path(__file__).resolve().parents[2] / "out")
    refuse_inside_repository(Path(tempfile.gettempdir()) / "somewhere-else")
