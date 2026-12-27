"""`python score.py`: the correctness trial in the isolated environment.

A real run needs `--allow-real-judge`, a ledger and `GOOGLE_API_KEY`, and always uses the committed
references, plan and labels. With `--stub-url` (loopback only) a dummy key is used.
"""

import argparse
import asyncio
import json
import os
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

from deepeval_judge import DeepEvalJudge

from tests.evaluation.judge.authorize import authorize, settle
from tests.evaluation.judge.correctness import (
    CORRECTNESS,
    labels_origin,
    load_labels,
    load_plan,
)
from tests.evaluation.judge.gate import RETRY_WAIT_SECONDS, RequestGate
from tests.evaluation.judge.inputs import load_input
from tests.evaluation.judge.preflight import check_provenance
from tests.evaluation.judge.references import load_references
from tests.evaluation.judge.report import write_report
from tests.evaluation.judge.resume import (
    endpoint_of,
    fingerprint,
    load_earlier,
    retried_of,
    scores_of,
    types_of,
    write_manifest,
)
from tests.evaluation.judge.scoring import run_scoring
from tests.evaluation.judge.trial import (
    preflight_regression,
    preflight_trial,
    render_trial,
    run_trial,
)
from tests.evaluation.safety import HarnessRefusedError, scrub

EVALUATION_DIR = Path(__file__).resolve().parents[1] / "tests/evaluation"
REFERENCES = EVALUATION_DIR / "references" / "v0.2.json"
LABELS = EVALUATION_DIR / "references" / "v0.2-correctness-labels.json"
PLAN = EVALUATION_DIR / "deepeval_plan_v0_2.json"
EVALUATION = {
    "provider": "real judge (provider API)",
    "stand-in": "simulated judge (local stand-in): these are not results",
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python score.py", description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default="gemini-3.1-flash-lite")
    parser.add_argument("--max-requests", type=int, required=True)
    parser.add_argument("--allow-real-judge", action="store_true")
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--stub-url")
    parser.add_argument("--pause-seconds", type=float, default=6.0)
    parser.add_argument("--retry-wait-seconds", type=float, default=RETRY_WAIT_SECONDS)
    parser.add_argument("--resume", type=Path, help="run directory whose scores are reused")
    parser.add_argument("--revision", default="unknown")
    parser.add_argument(
        "--regression",
        action="store_true",
        help="one pass over any answers of the golden set: no controls, labels or gates",
    )
    return parser


def main() -> int:
    args = _parser().parse_args()
    stub = args.stub_url is not None
    key = "stub-key-not-a-secret" if stub else os.environ.get("GOOGLE_API_KEY", "")
    date = datetime.now(UTC).date().isoformat()
    try:
        endpoint = endpoint_of(stand_in=stub, revision=args.revision)
        data = load_input(args.input)
        plan = None if args.regression else load_plan(PLAN)
        ids = {case.case_id for case in data.cases}
        if not key:
            raise HarnessRefusedError("GOOGLE_API_KEY is required")
        labels = (
            load_labels(LABELS, ids) if plan is not None and (not stub or LABELS.exists()) else None
        )
        if not stub:
            body = json.loads(REFERENCES.read_text(encoding="utf-8"))
            check_provenance(data, load_references(REFERENCES, set(body["references"])))
        if not stub and plan is not None:
            same_input = (plan["source_report"], plan["source_sha256"], plan["cases"]) == (
                data.source_report,
                data.source_sha256,
                len(data.cases),
            )
            if plan["status"] != "approved" or not same_input:
                raise HarnessRefusedError("the controls are not the approved ones for this input")
            assert labels is not None  # noqa: S101 - loaded above for a real run
            doubtful = [k for k in plan["controls"] if labels.get(k) != "correct"]
            if doubtful:
                raise HarnessRefusedError(
                    f"controls on answers not labelled correct: {', '.join(doubtful)}"
                )
        gate = RequestGate(
            args.max_requests,
            pause_seconds=0.0 if stub else args.pause_seconds,
            retry_wait_seconds=0.0 if stub else args.retry_wait_seconds,
        )
        # Built before the reservation: a setup failure must not spend an authorisation.
        judge = DeepEvalJudge(model=args.model, api_key=key, gate=gate, stub_url=args.stub_url)
        made_by = fingerprint(
            input_bytes=args.input.read_bytes(),
            plan=plan,
            judge_model=judge.model,
            tool=judge.tool,
            tool_version=judge.tool_version,
            metric_settings={**judge.metric_settings, **CORRECTNESS.settings},
            revision=args.revision,
            endpoint=endpoint,
        )
        reused = load_earlier(args.resume, made_by) if args.resume else []
        earlier, earlier_types = scores_of(reused), types_of(reused)
        done = {*earlier, *((run, case, "error_types") for run, case in earlier_types)}
        planned = (
            preflight_regression(data, args.max_requests, done=done)
            if plan is None
            else preflight_trial(data, plan, args.max_requests, done=done, scores=earlier)
        )
        print(f"at most {planned} judge requests, retries apart (cap {args.max_requests})")
        kind = "regression" if plan is None else "trial"
        out = args.out / f"run-{datetime.now(UTC):%Y%m%dT%H%M%SZ}-{kind}"
        try:
            out.mkdir(parents=True)
            judge.trace.extend(reused)
            judge.trace_path = out / "trace.json"
            judge.save_trace()
            write_manifest(out, made_by)
        except OSError:
            raise HarnessRefusedError("the output directory cannot be written") from None
        try:
            authorize(
                base_url=args.stub_url,
                allow_real_judge=args.allow_real_judge,
                ledger=args.ledger,
                max_requests=args.max_requests,
                date=date,
                revision=args.revision,
                note=f"deepeval {kind}; {args.model}",
            )
        except Exception:
            shutil.rmtree(out, ignore_errors=True)  # created above: only this run's files
            raise
        try:
            if plan is None:
                report = asyncio.run(
                    run_scoring(
                        data,
                        judge,
                        gate,
                        date=date,
                        revision=args.revision,
                        profile=CORRECTNESS,
                        earlier=earlier,
                        earlier_types=earlier_types,
                        earlier_retried=retried_of(reused),
                        planned_requests=planned,
                    )
                )
                report.header["evaluation"] = EVALUATION[endpoint]
                report.header["endpoint"] = endpoint
                markdown, structured = write_report(report, out, [key])
                print(f"requests: {report.requests}\nreport: {markdown}\nreport: {structured}")
                scored = sum(a["scored"] for a in report.aggregates.values())
                return 0 if gate.closed is None and scored else 1
            result = asyncio.run(
                run_trial(
                    data,
                    plan,
                    judge,
                    gate,
                    date=date,
                    revision=args.revision,
                    earlier=earlier,
                    earlier_types=earlier_types,
                    labels=labels,
                    origin=labels_origin(LABELS) if labels else None,
                )
            )
            body = {"evaluation": EVALUATION[endpoint], "endpoint": endpoint, **result}
            for part in (*body["passes"], body["controls"]):
                part["header"]["endpoint"] = endpoint
            stem = out / f"{date}-rag-quality-trial-deepeval"
            report = stem.with_suffix(".json")
            text = json.dumps(body, indent=2, ensure_ascii=False) + "\n"
            report.write_text(scrub(text, [key]), encoding="utf-8")
            stem.with_suffix(".md").write_text(scrub(render_trial(body), [key]), encoding="utf-8")
            print(json.dumps(result["gates"], indent=2))
            print(f"requests: {result['requests']}\nreport: {report}")
            passed = all(item["passed"] is True for item in result["gates"].values())
        finally:
            judge.save_trace()
            problems = {
                f"{r.get('status', '')} {r.get('error', r.get('finish_reason', ''))}"[:160].strip()
                for entry in judge.trace
                if "reused_from" not in entry
                for r in entry.get("requests", [])
                if "error" in r or r.get("finish_reason") not in (None, "STOP")
            }
            for problem in sorted(problems)[:5]:
                print(scrub(f"provider problem: {problem}", [key]), file=sys.stderr)
            if not stub and args.ledger is not None:
                settle(args.ledger, reserved=args.max_requests, requests=gate.requests)
        return 0 if gate.closed is None and passed else 1
    except HarnessRefusedError as refusal:
        print(scrub(f"refused: {refusal}", [key]), file=sys.stderr)
        return 2
    except Exception as failure:  # noqa: BLE001 - never let a traceback carry a secret
        text = scrub(str(failure), [key])[:200]
        print(f"unexpected failure ({type(failure).__name__}): {text}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
