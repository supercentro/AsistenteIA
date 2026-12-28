"""`python -m tests.evaluation.pipeline.diagnose`: the bounded RAGAS diagnostic.

One container of the RAGAS judge image, its own authorisation in the pipeline ledger and its own
report. No database, no run record and no result file. Exit codes: 0 read, 1 incomplete,
2 refused. With `--compare-formats`, the comparison of the two output formats instead; with
`--validate-format`, the validation of the new format on cases that work today.
"""

import argparse
import json
import os
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from tests.evaluation.budget import load_ledger, remaining, require_budget, reserve_run, settle_run
from tests.evaluation.judge import formats, validation
from tests.evaluation.judge.diagnostic import CAP, PLANNED, TARGETS
from tests.evaluation.judge.validation_cases import UNITS
from tests.evaluation.pipeline.__main__ import IMAGES, LEDGER, REFUSED
from tests.evaluation.pipeline.docker import Environment, Runner, run_command
from tests.evaluation.pipeline.lock import ledger_lock
from tests.evaluation.pipeline.plan import BACKEND, code_digest
from tests.evaluation.safety import HarnessRefusedError, scrub


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tests.evaluation.pipeline.diagnose")
    parser.add_argument("--run-dir", type=Path, required=True, help="new, outside the repository")
    parser.add_argument("--plan", action="store_true", help="show the cost and send nothing")
    parser.add_argument("--rehearse", action="store_true", help="fake judge, no network")
    parser.add_argument("--unusable", type=int, default=0, help="rehearsal: empty outputs")
    parser.add_argument("--cut", type=int, default=0, help="rehearsal: outputs cut short")
    parser.add_argument("--fail-after", type=int, help="rehearsal: refuse requests after N")
    parser.add_argument("--oracle", choices=("expected", "accepting"), help="rehearsal only")
    asked = parser.add_mutually_exclusive_group()
    asked.add_argument("--compare-formats", action="store_true", help="both output formats")
    asked.add_argument("--validate-format", action="store_true", help="working cases")
    parser.add_argument("--revision", default="rehearsal")
    parser.add_argument("--judge-model", default="gemini-3.1-flash-lite")
    parser.add_argument("--ragas-image", default=IMAGES["ragas"])
    parser.add_argument("--allow-real-provider", action="store_true")
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--daily-limit", type=int, help="read in AI Studio")
    parser.add_argument("--used-today", type=int, help="read in AI Studio")
    return parser


def _pilot_input(run: int) -> Path:
    """The committed input of a pilot run, also after the change is archived."""
    pattern = f"**/reports/pilot-run-{run}/scoring-input.json"
    found = sorted((BACKEND.parent / "openspec" / "changes").glob(pattern))
    if len(found) != 1:
        raise HarnessRefusedError(f"the input of pilot run {run} was not found")
    return found[0]


@dataclass(frozen=True)
class Asked:
    """One of the three things the command does."""

    name: str  # of its ledger entry
    report: str
    cap: int
    planned: int
    runs: tuple[int, ...]  # the pilot runs it reads
    flags: tuple[str, ...]


def _asked(args: argparse.Namespace) -> Asked:
    runs = tuple(sorted({run for run, _ in TARGETS}))
    if args.compare_formats:
        flags = ("--compare-formats",)
        return Asked("format comparison", "comparison", formats.CAP, formats.PLANNED, runs, flags)
    if args.validate_format:
        cap, planned = validation.CAP, validation.PLANNED
        return Asked("format validation", "validation", cap, planned, (2,), ("--validate-format",))
    return Asked("RAGAS diagnostic", "diagnostic", CAP, PLANNED, runs, ())


def _refusal(args: argparse.Namespace, key: str) -> str | None:
    cap = _asked(args).cap
    if not args.allow_real_provider:
        return "a real run needs --allow-real-provider"
    if not key:
        return "GOOGLE_API_KEY is required"
    if args.revision in ("", "rehearsal", "unknown"):
        return "a real run needs --revision"
    if args.daily_limit is None or args.used_today is None or args.used_today < 0:
        return "a real run needs --daily-limit and --used-today"
    if args.used_today + cap > args.daily_limit:
        return "the cap does not fit in what is left of the daily limit"
    try:
        require_budget(load_ledger(args.ledger), cap)
    except HarnessRefusedError as refusal:
        return str(refusal)
    return None


def _show(args: argparse.Namespace, refused: str | None) -> None:
    asked = _asked(args)
    if args.validate_format:
        cases = ", ".join(dict.fromkeys(case_id for case_id, _ in UNITS))
        print(f"three metrics of {cases} (input of pilot run 2; C1 and C2 are controls)")
        print(f"{validation.REPEATS} times per format")
    else:
        times = f"{formats.REPEATS} times per format" if args.compare_formats else "3 times"
        for run, case_id in TARGETS:
            print(f"faithfulness of {case_id} (input of pilot run {run}), {times}")
    print(f"{asked.planned} requests planned, cap {asked.cap} with the passing retries")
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
    simulated = args.unusable or args.cut or args.fail_after is not None or args.oracle
    if simulated and not rehearse:
        words = "--unusable, --cut, --fail-after and --oracle"
        raise HarnessRefusedError(f"{words} are only for a rehearsal")
    if args.oracle and not args.validate_format:
        raise HarnessRefusedError("--oracle is only for --validate-format")
    asked = _asked(args)
    cap = asked.cap
    key = "" if rehearse else env.get("GOOGLE_API_KEY", "")
    if args.plan:
        _show(args, _refusal(args, key))
        return 0
    if not rehearse and (refused := _refusal(args, key)) is not None:
        raise HarnessRefusedError(refused)
    if directory.exists() and any(directory.iterdir()):
        raise HarnessRefusedError("--run-dir is not empty: a diagnostic is never resumed")
    inputs = {run: _pilot_input(run).read_bytes() for run in asked.runs}
    environment = Environment(
        runner, {k: v for k, v in env.items() if k != "GOOGLE_API_KEY"}, internal=rehearse
    )
    image = environment.image_id(args.ragas_image)
    (directory / "inputs").mkdir(parents=True, exist_ok=True)
    for run, content in inputs.items():
        (directory / "inputs" / f"run-{run}.json").write_bytes(content)
    record = {
        "revision": args.revision,
        "code": code_digest(),
        "judge_model": args.judge_model,
        "image_ragas": image,
        "endpoint": "stand-in" if rehearse else "provider",
    }
    (directory / "diagnostic-run.json").write_text(
        json.dumps(record, indent=1) + "\n", encoding="utf-8"
    )
    stage_ledger = directory / "ledger.json"
    if rehearse:
        arguments = ["python", "rehearse.py", "diagnose", "--unusable", str(args.unusable)]
        arguments += ["--cut", str(args.cut)]
        if args.fail_after is not None:
            arguments += ["--fail-after", str(args.fail_after)]
        if args.oracle:
            arguments += ["--oracle", args.oracle]
    else:
        arguments = ["python", "diagnose.py", "--allow-real-judge", "--ledger", "/run/ledger.json"]
    arguments += [
        "--inputs", "/run/inputs", "--out", "/run/diagnostic",
        "--model", args.judge_model, "--revision", args.revision,
    ]  # fmt: skip
    arguments += asked.flags
    name = asked.name
    variables = {"PYTHONPATH": "/b:/b/evaluation", "PYTHONDONTWRITEBYTECODE": "1"}
    if not rehearse:
        variables["GOOGLE_API_KEY"] = key
    mounts = [f"{BACKEND / name}:/b/{name}:ro" for name in ("app", "tests", "evaluation")]
    reserved = False
    try:
        environment.start(None)
        if not rehearse:
            # Before the first request, so that a killed process leaves it spent.
            with ledger_lock(args.ledger):
                require_budget(load_ledger(args.ledger), cap)
                reserve_run(
                    args.ledger,
                    calls=cap,
                    date=datetime.now(UTC).date().isoformat(),
                    mode="diagnostic",
                    revision=args.revision,
                    note=f"{name} {directory.name}; {args.judge_model}",
                )
            reserved = True
            stage_ledger.write_text(
                json.dumps({"authorised_total": cap, "spent": 0, "entries": []}), encoding="utf-8"
            )
        result = environment.stage(
            "diagnose",
            image,
            arguments,
            mounts=[*mounts, f"{directory}:/run"],
            workdir="/b/evaluation",
            env=variables,
        )
        output = scrub(result.output, [key])
        (directory / "diagnose.log").write_text(
            output + f"\nexit {result.code}\n", encoding="utf-8"
        )
        for line in output.splitlines():
            # Only its own lines: progress bars do not fit every console.
            if line.startswith(("run-", "requests:", "sheet:", "refused:", "unexpected failure")):
                print(line.encode("ascii", "replace").decode("ascii"))
    finally:
        environment.remove()  # first: a container still running could keep spending
        if reserved:
            with ledger_lock(args.ledger):
                spent = json.loads(stage_ledger.read_text(encoding="utf-8"))["spent"]
                settle_run(args.ledger, reserved=cap, calls=int(spent))
    report = asked.report
    written = (directory / "diagnostic" / f"{report}.json").exists()
    if result.code != 0 or not written:
        # The output is not printed whole (see above): say that something is there to read.
        log = directory / "diagnose.log"
        print(f"diagnostic container ended with exit {result.code}: see {log}", file=sys.stderr)
    if result.code == 2 or not written:
        return REFUSED
    return int(result.code != 0)


def main(
    argv: Sequence[str] | None = None,
    environ: Mapping[str, str] | None = None,
    runner: Runner = run_command,
) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as refused:  # argparse has already said why
        return REFUSED if refused.code else 0
    env: Mapping[str, str] = os.environ if environ is None else environ
    try:
        return _execute(args, env, runner)
    except HarnessRefusedError as refusal:
        print(scrub(f"refused: {refusal}", [env.get("GOOGLE_API_KEY", "")]), file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    raise SystemExit(main())
