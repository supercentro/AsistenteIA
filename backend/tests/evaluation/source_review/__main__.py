"""`python -m tests.evaluation.source_review prepare|collect|report`: offline, no model."""

import argparse
import hashlib
import json
import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from app.core.config import Settings
from app.rag.embedder import Embedder, FakeEmbedder, build_embedder
from tests.db_support import drop_everything
from tests.evaluation.__main__ import (  # noqa: PLC2701 - the harness helpers, not a second copy
    DEFAULT_SET,
    PLACEHOLDER_SECRET,
    _password_forms,
    prepare_schema,
)
from tests.evaluation.cases import GoldenSetError, load_golden_set
from tests.evaluation.guards import HarnessRefusedError, assert_isolated_database, scrub
from tests.evaluation.source_review import collect, evidence
from tests.evaluation.source_review.prepare import (
    Prepared,
    PrepareStoppedError,
    prepare,
    refuse_inside_repository,
    write_outputs,
)
from tests.evaluation.source_review.report import final_report, render_markdown

DEFAULT_EVIDENCE = (
    Path(__file__).resolve().parents[4]
    / "openspec/changes/archive/2026-12-05-student-preferences-real-model-evaluation"
    / "reports/stage-b"
)
PROMPT = (
    Path(__file__).resolve().parents[4]
    / "openspec/changes/source-attribution-offline-evaluation/reviewer-prompt.md"
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tests.evaluation.source_review", description=__doc__
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    p.add_argument("--golden-set", type=Path, default=DEFAULT_SET)
    p.add_argument("--out", type=Path, required=True, help="folder outside the repository")
    p.add_argument("--prompt", type=Path, default=PROMPT)
    p.add_argument("--seed", type=int, default=20261205)
    p.add_argument("--controls-per-kind", type=int, default=24)
    p.add_argument("--embedder", choices=["local", "fake"], default="local")
    p.add_argument("--image-id", default="")
    p.add_argument("--create-schema", action="store_true")
    c = sub.add_parser("collect")
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--labels-a", type=Path, required=True)
    c.add_argument("--labels-b", type=Path, required=True)
    c.add_argument("--owner", type=Path)
    c.add_argument("--prompt", type=Path, default=PROMPT)
    r = sub.add_parser("report")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    r.add_argument("--report-dir", type=Path, required=True)
    return parser


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_prepare(args: argparse.Namespace, env: Mapping[str, str]) -> int:
    refuse_inside_repository(args.out)
    # The review never uses a provider: a key in the environment must not even reach `Settings`.
    os.environ.pop("GOOGLE_API_KEY", None)
    runs = evidence.load_runs(args.evidence)
    golden = load_golden_set(args.golden_set)
    header = runs[0].header
    settings = Settings(
        database_url="postgresql+psycopg://unused:unused@localhost/unused",  # replaced below
        jwt_secret=PLACEHOLDER_SECRET,
        cors_origins=["http://localhost:5173"],
        app_env="test",
        embedder_backend=args.embedder,
        llm_backend="fake",
        chat_top_k=int(header["top_k"]),
        chat_relevance_threshold=float(header["threshold"]),
    )
    url = env.get("TEST_DATABASE_URL")
    if not url:
        raise HarnessRefusedError("TEST_DATABASE_URL is required (see backend/.env.test.example)")
    app_url = env.get("DATABASE_URL")
    if not app_url:
        raise HarnessRefusedError(
            "DATABASE_URL (the application database the guard compares with) is required"
        )
    assert_isolated_database(url, app_url, env.get("APP_ENV", ""))
    settings = settings.model_copy(update={"database_url": url})
    embedder: Embedder = FakeEmbedder() if args.embedder == "fake" else build_embedder(settings)
    created = False
    try:
        created = prepare_schema(url, create=args.create_schema)
        prepared: Prepared = prepare(
            runs,
            golden,
            url,
            settings,
            embedder,
            seed=args.seed,
            controls_per_kind=args.controls_per_kind,
            image_id=args.image_id,
        )
    finally:
        if created:
            drop_everything(url)
    written = write_outputs(prepared, args.out, _sha(args.prompt))
    print(json.dumps(prepared.summary, ensure_ascii=False, indent=1))
    print(f"wrote {len(written)} files under {args.out}")
    return 0


def _run_collect(args: argparse.Namespace) -> int:
    private = args.out / "private"
    mapping = json.loads((private / "mapping.json").read_text(encoding="utf-8"))
    ids = set(mapping)
    prompt = _sha(args.prompt)
    a = collect.validate_label_file(
        json.loads(args.labels_a.read_text(encoding="utf-8")), ids, prompt
    )
    b = collect.validate_label_file(
        json.loads(args.labels_b.read_text(encoding="utf-8")), ids, prompt
    )
    stats = {
        "A": collect.control_stats(a.labels, mapping),
        "B": collect.control_stats(b.labels, mapping),
    }
    outcome = collect.agree(
        mapping,
        a.labels,
        b.labels,
        reliable=(stats["A"].reliable, stats["B"].reliable),
        flagged=a.flagged | b.flagged,
    )
    collect.require_queue_within_ceiling(outcome.queue)
    sample = collect.owner_sample(outcome.agreed, seed=20261205)
    owner_body = json.loads(args.owner.read_text(encoding="utf-8")) if args.owner else {}
    decisions = collect.validate_owner_decisions(owner_body, mapping) if args.owner else {}
    source = collect.decisions_source(owner_body) if args.owner else "none"
    human = source == "owner"
    confirmation = collect.confirm(outcome.agreed, sample, decisions, human=human)
    final = {**outcome.agreed, **collect.settle(outcome.queue, decisions)}
    state = {
        "agreed": outcome.agreed,
        "queue": outcome.queue,
        "pending": outcome.pending,
        "sample": sorted(sample),
        "decisions_source": source,
        "human_validated": human,
        "final": final,
        "confirmation": {"status": confirmation.status, "rates": confirmation.rates},
        "controls": {
            k: {
                "errors": v.errors,
                "total": v.total,
                "ambiguous": v.ambiguous,
                "reliable": v.reliable,
            }
            for k, v in stats.items()
        },
        "rejected": {"A": a.rejected, "B": b.rejected},
    }
    (private / "collected.json").write_text(json.dumps(state, indent=1), encoding="utf-8")
    print(
        json.dumps(
            {
                k: (len(v) if isinstance(v, (dict, list)) else v)
                for k, v in state.items()
                if k != "confirmation"
            },
            indent=1,
        )
    )
    return 0


def _run_report(args: argparse.Namespace) -> int:
    private = args.out / "private"
    runs = evidence.load_runs(args.evidence)
    prepared = json.loads((private / "prepare-report.json").read_text(encoding="utf-8"))
    state = json.loads((private / "collected.json").read_text(encoding="utf-8"))
    problems = [
        f"{run}: {row}"
        for run, row in prepared["historical"].items()
        if row["from_stored_file"] != row["stored_figure"]
        or row["recomputed_on_reproducible_cases"] != row["stored_restricted_to_them"]
    ]
    if problems:
        print("the historical checks differ; no split is shown:", problems, file=sys.stderr)
        return 3
    result = final_report(
        runs,
        json.loads((private / "mapping.json").read_text(encoding="utf-8")),
        json.loads((private / "deterministic.json").read_text(encoding="utf-8")),
        state["final"],
        state["queue"],
        state["pending"],
        historical=prepared["historical"],
        confirmation=state["confirmation"]["status"],
        controls=state["controls"],
        digests=prepared["digests"],
        provenance={
            "decisions_source": state.get("decisions_source", "unspecified"),
            "human_validated": bool(state.get("human_validated", False)),
        },
    )
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / "report.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (args.report_dir / "report.md").write_text(render_markdown(result), encoding="utf-8")
    return 0


def main(argv: Sequence[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    args = _parser().parse_args(argv)
    env: Mapping[str, str] = os.environ if environ is None else environ
    secrets = [env.get("TEST_DATABASE_URL", ""), env.get("DATABASE_URL", "")]
    secrets += _password_forms(env.get("TEST_DATABASE_URL", ""))
    try:
        if args.command == "prepare":
            return _run_prepare(args, env)
        if args.command == "collect":
            return _run_collect(args)
        return _run_report(args)
    except (
        PrepareStoppedError,
        collect.QueueTooLargeError,
        collect.LabelFileError,
        HarnessRefusedError,
        GoldenSetError,
    ) as stop:
        print(scrub(f"stopped: {stop}", secrets), file=sys.stderr)
        return 3
    except Exception as failure:  # noqa: BLE001 - never let a traceback carry a secret
        print(
            f"unexpected failure ({type(failure).__name__}): {scrub(str(failure), secrets)[:200]}",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
