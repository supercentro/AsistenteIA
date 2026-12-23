"""`python -m tests.evaluation.judge export|compare|contrast`: never calls a model.

`export` needs the backend environment and a disposable test database; `compare` and `contrast`
only read files. Scoring lives in the isolated project `backend/evaluation/`.
"""

import argparse
import json
import os
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path

from tests.evaluation.judge.comparison import compare
from tests.evaluation.judge.labels import contrast
from tests.evaluation.safety import HarnessRefusedError, scrub

EVALUATION = Path(__file__).resolve().parents[1]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tests.evaluation.judge", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    e = sub.add_parser("export")
    e.add_argument("--source", type=Path, required=True, help="archived answers report (JSON)")
    e.add_argument("--out", type=Path, required=True)
    e.add_argument("--references", type=Path, default=EVALUATION / "references" / "v0.2.json")
    e.add_argument("--golden-set", type=Path, default=EVALUATION / "golden_set")
    e.add_argument("--create-schema", action="store_true")
    c = sub.add_parser("compare")
    c.add_argument("--baseline", type=Path, required=True)
    c.add_argument("--report", type=Path, required=True)
    c.add_argument("--noise", default="", help="metric=difference, comma separated")
    k = sub.add_parser("contrast")
    k.add_argument("--report", type=Path, required=True)
    k.add_argument("--decisions", type=Path, required=True)
    k.add_argument("--mapping", type=Path, required=True)
    k.add_argument("--run", default="baseline")
    k.add_argument("--faithful-at", type=float, default=0.8)
    return parser


def _export(args: argparse.Namespace, env: Mapping[str, str]) -> int:
    # Imported here: the other commands run without the product.
    from app.rag.embedder import build_embedder
    from tests.db_support import drop_everything
    from tests.evaluation.__main__ import PLACEHOLDER_SECRET, prepare_schema
    from tests.evaluation.cases import load_golden_set
    from tests.evaluation.guards import assert_isolated_database
    from tests.evaluation.judge.export import export
    from tests.evaluation.judge.inputs import write_input
    from tests.evaluation.judge.references import load_references
    from tests.evaluation.source_review.context import rebuild_contexts

    # No provider is used: a key in the environment must not even reach the settings.
    os.environ.pop("GOOGLE_API_KEY", None)
    url, app_url = env.get("TEST_DATABASE_URL"), env.get("DATABASE_URL")
    if not url or not app_url:
        raise HarnessRefusedError("TEST_DATABASE_URL and DATABASE_URL are required")
    assert_isolated_database(url, app_url, env.get("APP_ENV", ""))
    golden = load_golden_set(args.golden_set)
    refs = load_references(args.references, {case.id for case in golden.cases})
    header = json.loads(args.source.read_text(encoding="utf-8"))["header"]
    from app.core.config import Settings

    settings = Settings(
        database_url=url,
        jwt_secret=PLACEHOLDER_SECRET,
        cors_origins=["http://localhost:5173"],
        app_env="test",
        embedder_backend=header["embedder"],
        llm_backend="fake",
        chat_top_k=int(header["top_k"]),
        chat_relevance_threshold=float(header["threshold"]),
    )
    created = False
    try:
        created = prepare_schema(url, create=args.create_schema)
        embedder = build_embedder(settings)
        data = export(
            args.source,
            golden,
            lambda: rebuild_contexts(url, settings, golden, embedder)[0],
            refs,
        )
    finally:
        if created:
            drop_everything(url)
    write_input(data, args.out)
    approved = sum(1 for case in data.cases if case.reference is not None)
    print(f"exported {len(data.cases)} cases, {approved} with an approved reference")
    for item in data.excluded:
        print(f"excluded {item['case_id']}: {item['reason']}")
    return 0


def _compare(args: argparse.Namespace) -> int:
    noise = {}
    for part in filter(None, args.noise.split(",")):
        metric, _, value = part.partition("=")
        noise[metric.strip()] = float(value)
    result = compare(
        json.loads(args.baseline.read_text(encoding="utf-8")),
        json.loads(args.report.read_text(encoding="utf-8")),
        noise,
    )
    print(json.dumps(asdict(result), indent=2))
    return 1 if result.regressions or result.review or result.incompatible else 0


def _contrast(args: argparse.Namespace) -> int:
    report = json.loads(args.report.read_text(encoding="utf-8"))
    result = contrast(
        {case["case_id"]: case["scores"].get("faithfulness") for case in report["cases"]},
        json.loads(args.decisions.read_text(encoding="utf-8"))["decisions"],
        json.loads(args.mapping.read_text(encoding="utf-8")),
        run=args.run,
        faithful_at=args.faithful_at,
    )
    print(json.dumps(asdict(result), indent=2))
    return 0


def main(argv: Sequence[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    args = _parser().parse_args(argv)
    env: Mapping[str, str] = os.environ if environ is None else environ
    secrets = [env.get("TEST_DATABASE_URL", ""), env.get("DATABASE_URL", "")]
    try:
        if args.command == "export":
            return _export(args, env)
        return _compare(args) if args.command == "compare" else _contrast(args)
    except HarnessRefusedError as refusal:
        print(scrub(f"refused: {refusal}", secrets), file=sys.stderr)
        return 2
    except Exception as failure:  # noqa: BLE001 - never let a traceback carry a secret
        print(
            f"unexpected failure ({type(failure).__name__}): {scrub(str(failure), secrets)[:200]}",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
