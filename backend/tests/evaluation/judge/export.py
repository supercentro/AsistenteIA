"""Scoring input from an archived answers report (design D1). Runs in the backend environment.

The blocks are rebuilt offline by the production read path and each answer must reproduce its
stored citation classification, or it is not sent.
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from app.repositories.chunk_repository import ScoredChunk
from tests.evaluation.cases import GoldenSet, golden_set_digest
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput
from tests.evaluation.judge.references import References
from tests.evaluation.safety import HarnessRefusedError
from tests.evaluation.source_review.context import check_answer

JUDGED_KINDS = {"answerable", "follow_up"}
Rebuild = Callable[[], Mapping[str, Sequence[ScoredChunk]]]


def _retrieval(rows: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, float]]:
    """The figures of the configured (top-k, threshold) row."""
    row = next((item for item in rows if item.get("default")), None)
    if row is None:
        return {}
    figures: dict[str, dict[str, float]] = {
        group: dict(row[group]) for group in ("answerable", "follow_up", "trap")
    }
    figures["unanswerable"] = {
        "n": row["unanswerable_total"],
        "unanswerable_passed": row["unanswerable_passed"],
    }
    return figures


def export(source: Path, golden: GoldenSet, rebuild: Rebuild, refs: References) -> ScoringInput:
    try:
        raw = source.read_bytes()
        body = json.loads(raw)
        header = body["header"]
    except (OSError, ValueError, KeyError, TypeError):
        raise HarnessRefusedError(
            f"the source report {source.name!r} is missing or invalid"
        ) from None
    if header.get("golden_set_digest") != golden_set_digest(golden.root):
        raise HarnessRefusedError("the golden set digest differs from the one of the report")
    try:
        contexts = rebuild()
    except Exception as error:  # noqa: BLE001 - only the type: the text can hold the database URL
        raise HarnessRefusedError(f"the context rebuild failed ({type(error).__name__})") from None

    cases = {case.id: case for case in golden.cases}
    exported: list[ScoringCase] = []
    excluded: list[dict[str, str]] = []
    for record in body["answers"]:
        case_id = record["case_id"]
        case = cases[case_id]
        if case.kind not in JUDGED_KINDS:
            continue
        chunks = list(contexts.get(case_id, []))
        if not chunks:
            excluded.append({"case_id": case_id, "reason": "no retrieved block"})
            continue
        problem = check_answer(
            case,
            record,
            chunks,
            unsupported_stored=case_id in body["unsupported_cases"],
            stale_stored=case_id in body["stale_cases"],
            fallback_stored=case_id in body["fallback_cases"],
        )
        if problem is not None:
            excluded.append({"case_id": case_id, "reason": f"not reproduced: {problem}"})
            continue
        exported.append(
            ScoringCase(
                case_id=case_id,
                kind=case.kind,
                question=record["question"],
                history=[{"role": m.role, "content": m.content} for m in case.history],
                answer=record["answer"],
                blocks=[chunk.content for chunk in chunks],
                reference=refs.approved(case_id),
                cited_ranks=list(record["cited_ranks"]),
                fallback=bool(record["fallback"]),
                standalone=refs.approved_standalone(case_id),
                material_note=refs.material_note(case_id),
            )
        )
    return ScoringInput(
        golden_set_version=golden.version,
        golden_set_digest=header["golden_set_digest"],
        reference_version=refs.version,
        reference_digest=refs.digest,
        source_report=source.name,
        # Line endings depend on the checkout: the digest is of the LF form.
        source_sha256=hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
        generator_model=header["model"],
        source_revision=header["revision"],
        embedder=header["embedder"],
        citation=body["attribution"],
        retrieval=_retrieval(body["rows"]),
        cases=exported,
        excluded=excluded,
    )
