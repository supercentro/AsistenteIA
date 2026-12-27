"""The diagnostic inside the RAGAS judge image: faithfulness of the two inputs without a score.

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

from ragas_judge import RagasJudge

from tests.evaluation.judge.authorize import authorize, settle
from tests.evaluation.judge.diagnostic import CAP, PLANNED, TARGETS, diagnose
from tests.evaluation.judge.gate import RETRY_WAIT_SECONDS, RequestGate
from tests.evaluation.judge.inputs import load_input
from tests.evaluation.judge.preflight import check_provenance
from tests.evaluation.judge.references import load_references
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
    return parser


def main() -> int:
    args = _parser().parse_args()
    stub = args.stub_url is not None
    key = "stub-key-not-a-secret" if stub else os.environ.get("GOOGLE_API_KEY", "")
    date = datetime.now(UTC).date().isoformat()
    try:
        if not key:
            raise HarnessRefusedError("GOOGLE_API_KEY is required")
        cases, inputs = {}, {}
        for run, case_id in TARGETS:
            path = args.inputs / f"run-{run}.json"
            data = load_input(path)
            if not stub:
                body = json.loads(REFERENCES.read_text(encoding="utf-8"))
                check_provenance(data, load_references(REFERENCES, set(body["references"])))
            found = [case for case in data.cases if case.case_id == case_id]
            if not found:
                raise HarnessRefusedError(f"the input of run {run} has no case {case_id}")
            cases[(run, case_id)] = found[0]
            inputs[f"run-{run}"] = hashlib.sha256(path.read_bytes()).hexdigest()
        gate = RequestGate(
            CAP,
            pause_seconds=0.0 if stub else PAUSE_SECONDS,
            retry_wait_seconds=0.0 if stub else RETRY_WAIT_SECONDS,
        )
        judge = RagasJudge(model=args.model, api_key=key, gate=gate, stub_url=args.stub_url)
        args.out.mkdir(parents=True, exist_ok=True)
        judge.trace_path = args.out / "trace.json"
        judge.save_trace()
        authorize(
            base_url=args.stub_url,
            allow_real_judge=args.allow_real_judge,
            ledger=args.ledger,
            max_requests=CAP,
            date=date,
            revision=args.revision,
            note=f"diagnostic; {args.model}",
        )
        try:
            result = asyncio.run(diagnose(cases, judge, gate))
        finally:
            judge.save_trace()
            if not stub and args.ledger is not None:
                settle(args.ledger, reserved=CAP, requests=gate.requests)
        report = {
            "kind": "diagnostic",
            "note": "Not a measurement: no score of it is used anywhere.",
            "date": date,
            "revision": args.revision,
            "judge_model": judge.model,
            "tool_version": judge.tool_version,
            "metric_settings": judge.metric_settings,
            "endpoint": "stand-in" if stub else "provider",
            "inputs": inputs,
            "planned_requests": PLANNED,
            "cap": CAP,
            **result,
        }
        text = json.dumps(report, indent=1, ensure_ascii=False) + "\n"
        (args.out / "diagnostic.json").write_text(scrub(text, [key]), encoding="utf-8")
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
