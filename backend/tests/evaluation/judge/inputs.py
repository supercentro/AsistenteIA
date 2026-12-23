"""The file that goes from the backend environment to the scorer (design D1)."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from tests.evaluation.safety import HarnessRefusedError


@dataclass(frozen=True)
class ScoringCase:
    case_id: str
    kind: str
    question: str
    history: list[dict[str, str]]
    answer: str
    blocks: list[str]  # every retrieved block, in rank order
    reference: str | None  # only an approved reference
    cited_ranks: list[int]
    fallback: bool
    standalone: str | None = None  # only the approved standalone form of a follow-up
    material_note: str | None = None  # the material covers the question only partly


@dataclass(frozen=True)
class ScoringInput:
    golden_set_version: str
    golden_set_digest: str
    reference_version: str
    reference_digest: str
    source_report: str
    source_sha256: str
    generator_model: str
    source_revision: str
    embedder: str
    citation: dict[str, dict[str, Any]]  # attribution figures of the source report, per group
    retrieval: dict[str, dict[str, float]]  # configured (top-k, threshold) row, per group
    cases: list[ScoringCase]
    excluded: list[dict[str, str]]  # case_id and reason of what is never sent


def write_input(data: ScoringInput, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(asdict(data), indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")


def load_input(path: Path) -> ScoringInput:
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
        cases = [ScoringCase(**item) for item in body.pop("cases")]
        return ScoringInput(cases=cases, **body)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise HarnessRefusedError(
            f"the scoring input {path.name!r} is missing or invalid"
        ) from None
