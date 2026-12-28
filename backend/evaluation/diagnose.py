"""The diagnostic inside the RAGAS judge image: faithfulness of the two inputs without a score.

With `--compare-formats` each input is also asked with a JSON schema response, and the report
is `comparison.json` with a sheet of statements to mark and its key apart. With
`--validate-format` the three metrics of the fixed working cases and controls are asked in both
formats; the report is `validation.json`, with its own sheet and key.

Same adapter, settings, model, format and token limit as `score.py`. It writes a report and the
trace of its requests, never a result file. Exit codes: 0 read, 1 incomplete, 2 refused.
"""

import argparse
import asyncio
import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from random import SystemRandom
from typing import Any

from ragas_judge import RagasJudge
from ragas_schema_judge import SchemaRagasJudge

from tests.evaluation.judge import formats, validation
from tests.evaluation.judge.authorize import authorize, settle
from tests.evaluation.judge.diagnostic import CAP, PLANNED, TARGETS, diagnose
from tests.evaluation.judge.gate import RETRY_WAIT_SECONDS, RequestGate
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput, load_input
from tests.evaluation.judge.preflight import check_provenance
from tests.evaluation.judge.references import load_references
from tests.evaluation.judge.resume import write_atomically
from tests.evaluation.judge.validation_cases import build_cases
from tests.evaluation.safety import HarnessRefusedError, scrub

REFERENCES = Path(__file__).resolve().parents[1] / "tests/evaluation/references/v0.2.json"
PAUSE_SECONDS = 6.0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="diagnose.py")
    parser.add_argument("--inputs", type=Path, required=True, help="run-1.json and run-2.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", default="unknown")
    parser.add_argument("--allow-real-judge", action="store_true")
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--stub-url")
    asked = parser.add_mutually_exclusive_group()
    asked.add_argument("--compare-formats", action="store_true")
    asked.add_argument("--validate-format", action="store_true")
    return parser


def _write(out: Path, name: str, body: object, key: str) -> None:
    text = json.dumps(body, indent=1, ensure_ascii=False) + "\n"
    write_atomically(out / f"{name}.json", scrub(text, [key]))


def _read(path: Path, stub: bool) -> tuple[ScoringInput, str]:
    """The input of a pilot run, checked against the current golden set, and its digest."""
    data = load_input(path)
    if not stub:
        body = json.loads(REFERENCES.read_text(encoding="utf-8"))
        check_provenance(data, load_references(REFERENCES, set(body["references"])))
    return data, hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    args = _parser().parse_args()
    stub = args.stub_url is not None
    key = "stub-key-not-a-secret" if stub else os.environ.get("GOOGLE_API_KEY", "")
    date = datetime.now(UTC).date().isoformat()
    try:
        if not key:
            raise HarnessRefusedError("GOOGLE_API_KEY is required")
        cases: dict[tuple[int, str], ScoringCase] = {}
        fixed: dict[str, ScoringCase] = {}  # of the validation
        inputs: dict[str, str] = {}
        compared, validated = bool(args.compare_formats), bool(args.validate_format)
        if validated:
            data, inputs["run-2"] = _read(args.inputs / "run-2.json", stub)
            fixed = build_cases(data)
        else:
            for run, case_id in TARGETS:
                data, inputs[f"run-{run}"] = _read(args.inputs / f"run-{run}.json", stub)
                found = [case for case in data.cases if case.case_id == case_id]
                if not found:
                    raise HarnessRefusedError(f"the input of run {run} has no case {case_id}")
                cases[(run, case_id)] = found[0]
        both = compared or validated
        cap, planned = (formats.CAP, formats.PLANNED) if compared else (CAP, PLANNED)
        if validated:
            cap, planned = validation.CAP, validation.PLANNED
        gate = RequestGate(
            cap,
            pause_seconds=0.0 if stub else PAUSE_SECONDS,
            retry_wait_seconds=0.0 if stub else RETRY_WAIT_SECONDS,
        )
        args.out.mkdir(parents=True, exist_ok=True)
        classes: dict[str, type[RagasJudge]] = {"tools": RagasJudge}
        if both:
            classes["schema"] = SchemaRagasJudge
        judges: dict[str, Any] = {}
        for arm, build in classes.items():
            judges[arm] = build(model=args.model, api_key=key, gate=gate, stub_url=args.stub_url)
            name = f"trace-{arm}.json" if both else "trace.json"
            judges[arm].trace_path = args.out / name
            judges[arm].save_trace()
        judge = judges["tools"]
        authorize(
            base_url=args.stub_url,
            allow_real_judge=args.allow_real_judge,
            ledger=args.ledger,
            max_requests=cap,
            date=date,
            revision=args.revision,
            note=f"diagnostic; {args.model}",
        )
        header = {
            "kind": "diagnostic",
            "note": "Not a measurement: no score of it is used anywhere.",
            "date": date,
            "revision": args.revision,
            "judge_model": judge.model,
            "tool_version": judge.tool_version,
            "metric_settings": judge.metric_settings,
            "endpoint": "stand-in" if stub else "provider",
            "inputs": inputs,
            "planned_requests": planned,
            "cap": cap,
        }
        if both:
            header["metric_settings"] = {arm: j.metric_settings for arm, j in judges.items()}

        def keep(partial: dict[str, Any]) -> None:
            """After each attempt: a report that cannot be written does not stop a paid run."""
            try:
                save(partial)
            except OSError as failure:
                print(f"report not saved yet: {type(failure).__name__}", file=sys.stderr)

        def save(partial: dict[str, Any]) -> None:
            sheet, answers = validation.sheet(partial, fixed, SystemRandom())
            _write(args.out, "validation", header | partial, key)
            _write(args.out, "sheet", sheet, key)
            _write(args.out, "key", answers, key)

        try:
            if validated:
                result = asyncio.run(validation.compare(fixed, judges, gate, save=keep))
            elif compared:
                result = asyncio.run(formats.compare(cases, judges, gate))
            else:
                result = asyncio.run(diagnose(cases, judge, gate))
        finally:
            for each in judges.values():
                each.save_trace()
            if not stub and args.ledger is not None:
                settle(args.ledger, reserved=cap, requests=gate.requests)
        report = header | result
        if validated:
            save(result)
        elif compared:
            sheet, answers = formats.sheet(result, SystemRandom())
            _write(args.out, "comparison", report, key)
            _write(args.out, "sheet", sheet, key)
            _write(args.out, "key", answers, key)
        if both:
            # Nothing per arm is printed: the sheet is marked before anyone sees it.
            print(f"requests: {gate.requests}")
            print("sheet: written; mark it before opening the key")
            return int(any(a["outcome"] in ("lost", "not_sent") for a in result["attempts"]))
        _write(args.out, "diagnostic", report, key)
        for target in result["targets"]:
            print(f"run-{target['run']} {target['case_id']}: {target['reading']}")
        print(f"requests: {gate.requests}")
        return int(any(t["reading"] == "incomplete" for t in result["targets"]))
    except HarnessRefusedError as refusal:
        print(scrub(f"refused: {refusal}", [key]), file=sys.stderr)
        return 2
    except Exception as failure:  # noqa: BLE001 - never let a traceback carry a secret
        text = scrub(str(failure), [key])[:200]
        print(f"unexpected failure ({type(failure).__name__}): {text}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
