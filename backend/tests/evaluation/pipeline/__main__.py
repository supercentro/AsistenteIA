"""`python -m tests.evaluation.pipeline`: a full evaluation run, or what it would cost.

Exit codes: 0 complete, 1 partial (resume it), 2 refused. It reaches the provider only with
`--allow-real-provider`, an unused authorisation in the pipeline ledger and a key in the
environment. See `docs/development_guide.md`.
"""

import argparse
import json
import os
import sys
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tests.evaluation.budget import load_ledger, remaining, require_budget, reserve_run
from tests.evaluation.pipeline.docker import Environment, Runner, run_command
from tests.evaluation.pipeline.lock import ledger_lock
from tests.evaluation.pipeline.plan import (
    BACKEND,
    EVALUATION,
    RUN_CEILING,
    Cases,
    cases,
    code_digest,
    configuration,
    package_digest,
    worst_case,
)
from tests.evaluation.pipeline.run import Options, Run
from tests.evaluation.safety import HarnessRefusedError, scrub

GENERATOR = "gemini-3.1-flash-lite"  # the product default, part of the code digest too
LEDGER = EVALUATION / "pipeline-ledger.json"
COMPLETE, PARTIAL, REFUSED = 0, 1, 2
IMAGES = {
    "backend": "asistenteia-backend:latest",
    "ragas": "asistenteia-ragfw-judge:latest",
    "deepeval": "asistenteia-deepeval-judge:latest",
    "database": "pgvector/pgvector:0.8.7-pg15",
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tests.evaluation.pipeline")
    parser.add_argument("--run-dir", type=Path, required=True, help="outside the repository")
    parser.add_argument("--plan", action="store_true", help="show the cost and send nothing")
    parser.add_argument("--resume", action="store_true", help="continue the run of --run-dir")
    parser.add_argument("--rehearse", action="store_true", help="fake models, no network")
    parser.add_argument(
        "--simulate", action="append", default=[], metavar="STAGE:CALLS",
        help="rehearsal only: STAGE:CALLS (the provider fails after them), answers-fail:3,7 "
        "(those calls fail) or ragas-unusable:N, deepeval-unusable:N (unusable outputs)",
    )  # fmt: skip
    parser.add_argument("--revision", default="rehearsal")
    parser.add_argument("--judge-model", default="gemini-3.1-flash-lite")
    parser.add_argument("--allow-real-provider", action="store_true")
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--max-requests", type=int, default=0, help="cap of this run")
    parser.add_argument("--daily-limit", type=int, help="read in AI Studio")
    parser.add_argument("--used-today", type=int, help="read in AI Studio")
    parser.add_argument("--accept-retrieval", choices=["regression", "incomplete", "uncalibrated"])
    parser.add_argument("--splitters", type=Path, help="the langchain_text_splitters package")
    for name, image in IMAGES.items():
        parser.add_argument(f"--{name}-image", default=image)
    return parser


def _splitters(given: Path | None) -> Path:
    if given is not None:
        found = [given]
    else:
        found = [
            *BACKEND.glob(".venv/Lib/site-packages/langchain_text_splitters"),
            *BACKEND.glob(".venv/lib/python*/site-packages/langchain_text_splitters"),
        ]
    if not found or not found[0].is_dir():
        raise HarnessRefusedError("langchain_text_splitters not found: run `uv sync` or pass it")
    return found[0].resolve()


_SIMULATED = ("answers", "ragas", "deepeval", "ragas-unusable", "deepeval-unusable")


def _simulated(values: Sequence[str], rehearse: bool) -> dict[str, str]:
    found: dict[str, str] = {}
    for value in values:
        name, _, calls = value.partition(":")
        numbers = calls.split(",") if name == "answers-fail" else [calls]
        known = name == "answers-fail" or name in _SIMULATED
        if not (rehearse and known and all(number.isdigit() for number in numbers)):
            raise HarnessRefusedError("--simulate is STAGE:CALLS and only for a rehearsal")
        found[name] = calls
    return found


def _state(directory: Path, resume: bool) -> dict[str, Any] | None:
    path = directory / "run.json"
    if not path.exists():
        if resume or (directory.exists() and any(directory.iterdir())):
            raise HarnessRefusedError("the run directory has no run to resume or is not empty")
        return None
    if not resume:
        raise HarnessRefusedError("the run directory holds a run: use --resume or another one")
    try:
        body: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        dict(body["fingerprint"]), dict(body["stages"]), int(body["attempts"])
    except (OSError, ValueError, KeyError, TypeError):
        raise HarnessRefusedError("run.json cannot be read") from None
    return body


def _answered(directory: Path) -> int:
    path = directory / "answers-checkpoint.json"
    if not path.exists():
        return 0
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
        return len(body["answers"])
    except (OSError, ValueError, KeyError, TypeError):
        raise HarnessRefusedError("the answers checkpoint cannot be read") from None


def _refusal(args: argparse.Namespace, planned: int, key: str) -> str | None:
    """Why a real run would not start; None when it would."""
    if not args.allow_real_provider:
        return "a real run needs --allow-real-provider"
    if not key:
        return "GOOGLE_API_KEY is required"
    if args.revision in ("", "rehearsal", "unknown"):
        return "a real run needs --revision"
    if args.daily_limit is None or args.used_today is None or args.used_today < 0:
        return "a real run needs --daily-limit and --used-today"
    if not planned <= args.max_requests <= RUN_CEILING:
        return f"--max-requests must be between the plan ({planned}) and {RUN_CEILING}"
    if args.used_today + args.max_requests > args.daily_limit:
        return "the cap does not fit in what is left of the daily limit"
    try:
        require_budget(load_ledger(args.ledger), args.max_requests)
    except HarnessRefusedError as refusal:
        return str(refusal)
    return None


def _show(args: argparse.Namespace, plan: Mapping[str, int], refused: str | None) -> None:
    for stage, count in plan.items():
        print(f"{stage} {count}")
    print(f"total {sum(plan.values())} requests in the worst case, retries apart")
    print("a second attempt, for an answer call that failed for a passing reason or for an")
    print("unusable score, only uses what is left over")
    try:
        ledger = load_ledger(args.ledger)
        print(f"ledger: {remaining(ledger)} left of {ledger.authorised_total}")
    except HarnessRefusedError as refusal:
        print(f"ledger: {refusal}")
    print("the run would be accepted" if refused is None else f"would be refused: {refused}")


def _execute(args: argparse.Namespace, env: Mapping[str, str], runner: Runner) -> int:
    directory = args.run_dir.resolve()
    if directory == BACKEND.parent or BACKEND.parent in directory.parents:
        raise HarnessRefusedError("--run-dir must be outside the repository")
    rehearse = bool(args.rehearse)
    simulate = _simulated(args.simulate, rehearse)
    key = "" if rehearse else env.get("GOOGLE_API_KEY", "")
    state = _state(directory, args.resume)
    found: Cases = cases()
    environment = Environment(
        runner, {k: v for k, v in env.items() if k != "GOOGLE_API_KEY"}, internal=rehearse
    )
    # Run by id, so that a tag that moves during a run changes nothing.
    images = {name: environment.image_id(getattr(args, f"{name}_image")) for name in IMAGES}
    splitters = _splitters(args.splitters)
    fingerprint = {
        "code": code_digest(),
        "revision": args.revision,
        "generator_model": "fake" if rehearse else GENERATOR,
        "judge_model": args.judge_model,
        "embedder": "local",
        "endpoint": "stand-in" if rehearse else "provider",
        "chunker": package_digest(splitters),
        **{f"image_{name}": image for name, image in images.items()},
    }
    if state is not None:
        differing = sorted(
            name
            for name in fingerprint.keys() | state["fingerprint"].keys()
            if fingerprint.get(name) != state["fingerprint"].get(name)
        )
        if differing:
            raise HarnessRefusedError(f"cannot resume: {', '.join(differing)} differs")
    plan = worst_case(found, {} if state is None else state["stages"], _answered(directory))
    planned = sum(plan.values())
    if args.plan:
        _show(args, plan, _refusal(args, planned, key))
        return COMPLETE
    if not rehearse and planned:
        refused = _refusal(args, planned, key)
        if refused is not None:
            raise HarnessRefusedError(refused)

    state = state or {
        "fingerprint": fingerprint,
        "configuration": configuration(fingerprint),
        "endpoint": fingerprint["endpoint"],
        "stages": {},
        "reports": {},
        "attempts": 0,
    }
    state["attempts"] += 1
    directory.mkdir(parents=True, exist_ok=True)
    cap = args.max_requests if not rehearse else RUN_CEILING
    spending = not rehearse and planned > 0
    options = Options(
        directory=directory,
        revision=args.revision,
        images=images,
        splitters=splitters,
        judge_model=args.judge_model,
        rehearse=rehearse,
        accept_retrieval=args.accept_retrieval,
        simulate=simulate,
        ledger=args.ledger if spending else None,
        cap=cap,
        key=key,
    )
    run = Run(options, environment, state, found)
    complete = False
    reserved = False
    try:
        environment.start(images["database"])
        if spending:
            # Before the first request, so that a killed process leaves it spent.
            with ledger_lock(args.ledger):
                # Again: another run may have reserved while this one was starting.
                require_budget(load_ledger(args.ledger), cap)
                reserve_run(
                    args.ledger,
                    calls=cap,
                    date=datetime.now(UTC).date().isoformat(),
                    mode="pipeline",
                    revision=args.revision,
                    note=f"pipeline run {directory.name}; {args.judge_model}",
                )
            reserved = True
        run.save()
        complete = run.all_stages()
    finally:
        environment.remove()  # first: a stage still running could keep spending
        if reserved:
            run.settle()
        if (directory / "run.json").exists():
            state["status"] = "complete" if complete else "partial"
            state.setdefault("requests", []).append(run.used())
            run.save()
            if reserved:
                run.record()
    print(f"run {state['status']}; {run.used()} requests; {directory}")
    return COMPLETE if complete else PARTIAL


def main(
    argv: Sequence[str] | None = None,
    environ: Mapping[str, str] | None = None,
    runner: Runner = run_command,
) -> int:
    args = _parser().parse_args(argv)
    env: Mapping[str, str] = os.environ if environ is None else environ
    try:
        return _execute(args, env, runner)
    except HarnessRefusedError as refusal:
        print(scrub(f"refused: {refusal}", [env.get("GOOGLE_API_KEY", "")]), file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    raise SystemExit(main())
