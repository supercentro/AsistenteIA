"""`python -m tests.evaluation.pipeline.diagnose`: the bounded RAGAS diagnostic.

One container of the RAGAS judge image, its own authorisation in the pipeline ledger and its own
report. No database, no run record and no result file. Exit codes: 0 read, 1 incomplete,
2 refused. With `--compare-formats`, the comparison of the two output formats instead; with
`--validate-format`, the validation of the new format on cases that work today; with
`--compare-models --stage 1|2`, the comparison of two judge models, one run per stage; with
`--first-session`, the one second session of stage 1.
"""

import argparse
import hashlib
import json
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cache, partial
from pathlib import Path

from tests.evaluation.budget import load_ledger, remaining, require_budget, reserve_run, settle_run
from tests.evaluation.judge import formats, validation
from tests.evaluation.judge.diagnostic import CAP, PLANNED, TARGETS
from tests.evaluation.judge.models import (
    CANDIDATE,
    CURRENT,
    STAGES,
    check_same_ground,
    check_same_material,
    first_session,
    first_stage,
)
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
    asked.add_argument("--compare-models", action="store_true", help="two judge models")
    parser.add_argument("--stage", type=int, choices=tuple(STAGES), help="of --compare-models")
    parser.add_argument("--first-stage", type=Path, help="stage 2: the marked directory of stage 1")
    parser.add_argument("--first-session", type=Path, help="stage 1 again: the first one's files")
    parser.add_argument("--cut-current", action="store_true", help="rehearsal: current model cut")
    parser.add_argument("--revision", default="rehearsal")
    parser.add_argument("--judge-model", default="gemini-3.1-flash-lite")
    parser.add_argument("--ragas-image", default=IMAGES["ragas"])
    parser.add_argument("--allow-real-provider", action="store_true")
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--daily-limit", type=int, help="read in AI Studio")
    parser.add_argument("--used-today", type=int, help="read in AI Studio")
    parser.add_argument("--candidate-daily-limit", type=int, help="of the candidate model")
    parser.add_argument("--candidate-used-today", type=int, help="of the candidate model")
    return parser


def _pilot_input(run: int) -> Path:
    """The committed input of a pilot run, also after the change is archived."""
    pattern = f"**/reports/pilot-run-{run}/scoring-input.json"
    found = sorted((BACKEND.parent / "openspec" / "changes").glob(pattern))
    if len(found) != 1:
        raise HarnessRefusedError(f"the input of pilot run {run} was not found")
    return found[0]


def _first_evidence() -> Path:
    """The committed files of the first session of stage 1, also after the change is archived."""
    pattern = "**/reports/models-stage1"
    found = sorted((BACKEND.parent / "openspec" / "changes").glob(pattern))
    if len(found) != 1:
        raise HarnessRefusedError("the evidence of the first session was not found")
    return found[0]


def _first_session_recorded() -> bool:
    try:
        return _first_evidence().is_dir()
    except HarnessRefusedError:
        return False


def _claim() -> Path:
    """Left by a second session in the Git directory every worktree of this clone shares."""
    git = BACKEND.parent / ".git"
    if git.is_file():  # a worktree: a pointer to its own directory, which names the shared one
        own = BACKEND.parent / git.read_text(encoding="utf-8").removeprefix("gitdir:").strip()
        git = own / (own / "commondir").read_text(encoding="utf-8").strip()
    if not git.is_dir():
        raise HarnessRefusedError("there is no Git directory to claim the second session in")
    return git / "rag-judge-second-session.claim"


def _check_committed(directory: Path) -> None:
    """The first session is the committed one, byte for byte, wherever it is read from."""
    manifest = (_first_evidence() / "SHA256SUMS").read_text(encoding="utf-8")
    for line in manifest.splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.removeprefix("*")
        if name == "diagnostic-run.json":
            path = directory.resolve().parent / name
        elif name.startswith("diagnostic/"):
            path = directory / name.removeprefix("diagnostic/")
        else:
            continue
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise HarnessRefusedError(f"{name} of --first-session is not the committed evidence")


@dataclass(frozen=True)
class Asked:
    """One of the things the command does."""

    name: str  # of its ledger entry
    report: str
    cap: int
    planned: int
    runs: tuple[int, ...]  # the pilot runs it reads
    flags: tuple[str, ...]


def _asked(args: argparse.Namespace) -> Asked:
    runs = tuple(sorted({run for run, _ in TARGETS}))
    if args.compare_models:
        planned, cap = STAGES[args.stage]
        name = f"model comparison stage {args.stage}"
        read = runs if args.stage == 1 else (2,)
        stage_flags: tuple[str, ...] = ("--compare-models", str(args.stage))
        if args.first_session is not None:
            name, stage_flags = f"{name} second session", (*stage_flags, "--second-session")
        return Asked(name, "models", cap, planned, read, stage_flags)
    if args.compare_formats:
        flags = ("--compare-formats",)
        return Asked("format comparison", "comparison", formats.CAP, formats.PLANNED, runs, flags)
    if args.validate_format:
        cap, planned = validation.CAP, validation.PLANNED
        return Asked("format validation", "validation", cap, planned, (2,), ("--validate-format",))
    return Asked("RAGAS diagnostic", "diagnostic", CAP, PLANNED, runs, ())


def _check_options(args: argparse.Namespace) -> None:
    """Options that only mean something together."""
    if args.compare_models != (args.stage is not None):
        raise HarnessRefusedError("--compare-models and --stage go together")
    if args.first_stage is not None and args.stage != 2:
        raise HarnessRefusedError("--first-stage is only for stage 2")
    if args.first_session is not None and args.stage != 1:
        raise HarnessRefusedError("--first-session is only for stage 1")
    if args.compare_models and args.judge_model != CURRENT:
        raise HarnessRefusedError(f"the control of the comparison is {CURRENT}")
    if args.cut_current and not args.compare_models:
        raise HarnessRefusedError("--cut-current is only for --compare-models")
    simulated = args.unusable or args.cut or args.fail_after is not None or args.oracle
    if (simulated or args.cut_current) and not args.rehearse:
        words = "--unusable, --cut, --cut-current, --fail-after and --oracle"
        raise HarnessRefusedError(f"{words} are only for a rehearsal")
    if args.oracle and not (args.validate_format or args.stage == 2):
        raise HarnessRefusedError("--oracle is only for --validate-format and for stage 2")


def _judged(args: argparse.Namespace) -> str:
    """The model or models a run asks, for its record and its ledger entry."""
    return f"{CURRENT} and {CANDIDATE}" if args.compare_models else args.judge_model


def _sent_before(path: Path, name: str) -> bool:
    """Whether the ledger holds a run of this stage that sent, or may have sent, a request."""
    entries = json.loads(path.read_text(encoding="utf-8")).get("entries", [])
    return any(
        str(e.get("note", "")).startswith(f"{name} ") and e.get("calls", 0) > 0 for e in entries
    )


def _digests() -> dict[str, str]:
    """The digest of each input file of stage 1, as its report records them."""
    return {
        f"run-{run}": hashlib.sha256(_pilot_input(run).read_bytes()).hexdigest()
        for run, _ in TARGETS
    }


def _check_second_session(args: argparse.Namespace, image_of: Callable[[], str]) -> None:
    """Decision 37: the first session allows it, the ledger holds that run of stage 1 and no
    other, and it asks on the same image and inputs."""
    if args.ledger.resolve() != LEDGER.resolve():
        raise HarnessRefusedError("a second session takes only the committed ledger")
    if _claim().exists():
        raise HarnessRefusedError(
            f"a second session was already started here ({_claim()}): there is no third"
        )
    _check_committed(args.first_session)
    first = first_session(args.first_session)
    entries = json.loads(args.ledger.read_text(encoding="utf-8")).get("entries", [])
    stage_one = f"{_asked(args).name.removesuffix(' second session')} "
    ran = [
        (e.get("revision"), e.get("calls"))
        for e in entries
        if str(e.get("note", "")).startswith(stage_one) and e.get("calls", 0) > 0
    ]
    if ran != [(first["revision"], first["requests"])]:
        raise HarnessRefusedError(
            "the ledger has to hold one run of stage 1, that of --first-session: there is no third"
        )
    check_same_material(args.first_session, image=image_of(), inputs=_digests())


def _check_ground(args: argparse.Namespace, image_of: Callable[[], str]) -> None:
    """Stage 2 only on the revision, code, image and input files of stage 1."""
    check_same_ground(
        args.first_stage,
        revision=args.revision,
        code=code_digest(),
        image=image_of(),
        inputs=_digests(),
    )


def _models_refusal(args: argparse.Namespace, cap: int, image_of: Callable[[], str]) -> str | None:
    """What only the model comparison asks: the candidate's quota, one run and the order."""
    limit, used = args.candidate_daily_limit, args.candidate_used_today
    if limit is None or used is None or used < 0:
        return "a real run needs --candidate-daily-limit and --candidate-used-today"
    if used + cap > limit:
        return "the cap does not fit in what is left of the candidate's daily limit"
    name = _asked(args).name
    if _sent_before(args.ledger, name):
        return f"the {name} was already run: it is not retried"
    # Whatever the ledger says: an older copy of it does not know of the first session.
    if args.stage == 1 and args.first_session is None and _first_session_recorded():
        return "stage 1 already has a committed first session: only --first-session can ask again"
    if args.first_session is not None:
        try:
            _check_second_session(args, image_of)
        except (HarnessRefusedError, ValueError) as refusal:
            return str(refusal)
    if args.stage == 2:
        if args.first_stage is None:
            return "stage 2 needs --first-stage, the marked directory of stage 1"
        try:
            first_stage(args.first_stage)
            _check_ground(args, image_of)
        except (HarnessRefusedError, ValueError) as refusal:
            return str(refusal)
    return None


def _refusal(args: argparse.Namespace, key: str, image_of: Callable[[], str]) -> str | None:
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
    return _models_refusal(args, cap, image_of) if args.compare_models else None


def _show(args: argparse.Namespace, refused: str | None) -> None:
    asked = _asked(args)
    if args.compare_models:
        print(f"judge models {CURRENT} (control) and {CANDIDATE}, function call")
    if args.first_session is not None:
        print("second session of stage 1, read on its own beside the first; there is no third")
    if args.validate_format or args.stage == 2:
        cases = ", ".join(dict.fromkeys(case_id for case_id, _ in UNITS))
        print(f"three metrics of {cases} (input of pilot run 2; C1 and C2 are controls)")
        print(f"{validation.REPEATS} times per {'model' if args.compare_models else 'format'}")
    else:
        times = f"{formats.REPEATS} times per format" if args.compare_formats else "3 times"
        times = f"{formats.REPEATS} times per model" if args.compare_models else times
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
    _check_options(args)
    asked = _asked(args)
    cap = asked.cap
    key = "" if rehearse else env.get("GOOGLE_API_KEY", "")
    environment = Environment(
        runner, {k: v for k, v in env.items() if k != "GOOGLE_API_KEY"}, internal=rehearse
    )
    # Looked up once: the image that is checked against stage 1 is the one that runs.
    image_of = cache(partial(environment.image_id, args.ragas_image))
    if args.plan:
        _show(args, _refusal(args, key, image_of))
        return 0
    if not rehearse and (refused := _refusal(args, key, image_of)) is not None:
        raise HarnessRefusedError(refused)
    if directory.exists() and any(directory.iterdir()):
        raise HarnessRefusedError("--run-dir is not empty: a diagnostic is never resumed")
    inputs = {run: _pilot_input(run).read_bytes() for run in asked.runs}
    image = image_of()
    (directory / "inputs").mkdir(parents=True, exist_ok=True)
    for run, content in inputs.items():
        (directory / "inputs" / f"run-{run}.json").write_bytes(content)
    record = {
        "revision": args.revision,
        "code": code_digest(),
        "judge_model": _judged(args),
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
        if args.cut_current:
            arguments += ["--cut-model", CURRENT]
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
                # Again under the lock: two commands may both have passed the checks above.
                if args.compare_models and _sent_before(args.ledger, name):
                    raise HarnessRefusedError(f"the {name} was already run: it is not retried")
                if args.first_session is not None:
                    claim = _claim()
                    try:  # exclusive: of two worktrees at once, one gets it
                        claim.open("x", encoding="utf-8").close()
                    except FileExistsError as taken:
                        raise HarnessRefusedError(
                            f"a second session was already started here ({claim})"
                        ) from taken
                try:
                    reserve_run(
                        args.ledger,
                        calls=cap,
                        date=datetime.now(UTC).date().isoformat(),
                        mode="diagnostic",
                        revision=args.revision,
                        note=f"{name} {directory.name}; {_judged(args)}",
                    )
                except BaseException:
                    if args.first_session is not None:
                        _claim().unlink()  # nothing was reserved, so nothing will be sent
                    raise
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
            if args.first_session is not None and int(spent) == 0:
                _claim().unlink()  # nothing was sent: it can be asked again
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
