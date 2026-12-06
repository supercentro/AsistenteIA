"""`prepare`: rebuild the retrieved blocks, check them against the stored runs, write the packets.

Offline: the answer files, the golden set and a disposable database are its only inputs. It stops
before writing any packet when the rebuilt context cannot be trusted (design D2).
"""

import hashlib
import json
import platform
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import text

from app.core.config import Settings
from app.core.database import create_db_engine
from app.rag.embedder import Embedder
from app.repositories.chunk_repository import ScoredChunk
from tests.evaluation.attribution import classify_answer
from tests.evaluation.cases import GoldenSet, golden_set_digest
from tests.evaluation.source_review import evidence
from tests.evaluation.source_review.context import check_answer, rebuild_contexts
from tests.evaluation.source_review.packets import PREAMBLE, Review, build_review, render_packets
from tests.evaluation.source_review.report import historical_checks, prepare_summary

MAX_NOT_REPRODUCIBLE = 0.10


class PrepareStoppedError(RuntimeError):
    """The preparation stops and the owner decides; the message says why."""


@dataclass(frozen=True)
class Prepared:
    review: Review
    summary: dict[str, Any]
    historical: dict[str, Any]
    packets_text: str


def _view(contexts: Mapping[str, list[ScoredChunk]]) -> dict[str, list[tuple[str, int, str]]]:
    return {
        case_id: [(c.document_filename, c.chunk_index, c.content) for c in chunks]
        for case_id, chunks in contexts.items()
    }


def environment(url: str, settings: Settings, image_id: str) -> dict[str, Any]:
    """What the determinism of the rebuild depends on, recorded in the report."""
    info: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "embedder": settings.embedder_backend,
        "image_id": image_id,
    }
    try:
        import torch  # noqa: PLC0415 - only when the local embedder is installed

        info["torch"] = torch.__version__
        info["torch_threads"] = torch.get_num_threads()
    except ImportError:
        info["torch"] = None
    engine = create_db_engine(url)
    try:
        with engine.connect() as connection:
            info["postgres"] = connection.execute(text("SHOW server_version")).scalar()
            info["pgvector"] = connection.execute(
                text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
            ).scalar()
    finally:
        engine.dispose()
    return info


def prepare(
    runs: list[evidence.RunEvidence],
    golden: GoldenSet,
    url: str,
    settings: Settings,
    embedder: Embedder,
    *,
    seed: int,
    controls_per_kind: int,
    image_id: str = "",
    skip_historical_checks: bool = False,
) -> Prepared:
    stored_problems = [] if skip_historical_checks else evidence.check_stored_counts(runs)
    if stored_problems:
        raise PrepareStoppedError("; ".join(stored_problems))
    digest = golden_set_digest(golden.root)
    for run in runs:
        if run.header.get("golden_set_digest") != digest:
            raise PrepareStoppedError(f"{run.label}: the golden set digest differs from the run's")
    first, texts, _ = rebuild_contexts(url, settings, golden, embedder)
    second, texts_again, _ = rebuild_contexts(url, settings, golden, embedder)
    if _view(first) != _view(second) or texts != texts_again:
        raise PrepareStoppedError("two rebuilds of the context are not identical")
    cases = {case.id: case for case in golden.cases}
    not_reproducible: set[tuple[str, str]] = set()
    reasons: dict[str, str] = {}
    recomputed: dict[str, int] = {}
    restricted: dict[str, int] = {}
    fallbacks: dict[str, int] = {}
    for run in runs:
        recomputed[run.label] = 0
        fallbacks[run.label] = sum(1 for a in run.answers if a["fallback"])
        for record in run.answers:
            case = cases[record["case_id"]]
            problem = check_answer(
                case,
                record,
                first[case.id],
                unsupported_stored=case.id in run.unsupported_cases,
                stale_stored=case.id in run.stale_cases,
                fallback_stored=case.id in run.fallback_cases,
            )
            if problem is not None:
                not_reproducible.add((run.label, case.id))
                reasons[f"{run.label}/{case.id}"] = problem
            elif classify_answer(case, record["answer"], first[case.id]).unsupported:
                recomputed[run.label] += 1
        restricted[run.label] = sum(
            1 for c in run.unsupported_cases if (run.label, c) not in not_reproducible
        )
    historical, problems = historical_checks(runs, recomputed, restricted)
    if not skip_historical_checks and problems:
        raise PrepareStoppedError("; ".join(problems))
    pairs = [pair for run in runs for pair in evidence.pairs_of(run)]
    lost = sum(1 for p in pairs if (p.run, p.case_id) in not_reproducible)
    if pairs and lost / len(pairs) > MAX_NOT_REPRODUCIBLE:
        raise PrepareStoppedError(
            f"{lost} of {len(pairs)} pairs are not reproducible (over 10%): "
            f"{sorted(reasons.items())[:5]}"
        )
    review = build_review(
        runs, golden, first, texts, not_reproducible, seed=seed, controls_per_kind=controls_per_kind
    )
    again = build_review(
        runs,
        golden,
        second,
        texts_again,
        not_reproducible,
        seed=seed,
        controls_per_kind=controls_per_kind,
    )
    text_a, text_b = render_packets(review.packets), render_packets(again.packets)
    if text_a != text_b or review.mapping != again.mapping:
        raise PrepareStoppedError("two preparations do not give identical packets")
    summary = prepare_summary(
        runs,
        review.mapping,
        review.deterministic,
        reproducible_pairs=len(pairs) - lost,
        environment=environment(url, settings, image_id),
        digests={
            "golden_set": digest,
            "packets_txt": hashlib.sha256(text_a.encode("utf-8")).hexdigest(),
            **{f"run:{run.label}": run.sha256 for run in runs},
        },
        fallbacks=fallbacks,
    )
    summary["not_reproducible_reasons"] = reasons
    summary["seed"] = seed
    return Prepared(review, summary, historical, text_a)


def refuse_inside_repository(out: Path) -> None:
    repo = Path(__file__).resolve().parents[4]
    if repo in out.resolve().parents or out.resolve() == repo:
        raise PrepareStoppedError("the output folder must be outside the repository")


def write_outputs(prepared: Prepared, out: Path, prompt_sha256: str) -> list[Path]:
    packets_dir, private = out / "packets", out / "private"
    packets_dir.mkdir(parents=True, exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    review = prepared.review
    files = {
        packets_dir / "packets.txt": prepared.packets_text,
        packets_dir / "packets.json": json.dumps(
            {"preamble": PREAMBLE, "packets": [asdict(p) for p in review.packets]},
            ensure_ascii=False,
            indent=1,
        ),
        private / "mapping.json": json.dumps(review.mapping, ensure_ascii=False, indent=1),
        private / "deterministic.json": json.dumps(review.deterministic, indent=1),
        private / "prepare-report.json": json.dumps(
            {
                **prepared.summary,
                "historical": prepared.historical,
                "reviewer_prompt_sha256": prompt_sha256,
            },
            ensure_ascii=False,
            indent=1,
        ),
        private / "controls-for-owner.md": _controls_markdown(prepared),
    }
    for path, content in files.items():
        path.write_text(content, encoding="utf-8", newline="\n")
    return list(files)


def _controls_markdown(prepared: Prepared) -> str:
    lines = ["# Controls to confirm before any reviewer starts", ""]
    by_id = {p.id: p for p in prepared.review.packets}
    for identifier, entry in sorted(
        prepared.review.mapping.items(), key=lambda kv: str(kv[1].get("type"))
    ):
        if entry["kind"] != "control":
            continue
        packet = by_id[identifier]
        lines += [
            f"## {entry['type']} ({identifier})",
            f"- statement ({entry['statement_file']}): {packet.statements[0]}",
            f"- block ({entry['block_file']}): {packet.block['text']}",
            "",
        ]
    print(f"{len(prepared.review.mapping)} entries", file=sys.stderr)
    return "\n".join(lines)
