"""The two judge models against the local stand-in: what each of them sends.

No key, no cost. Run with `--network none` and the two archived inputs:
`python verify_models.py <directory with run-1.json and run-2.json>`.
It passes only when, for every request of both stages of the experiment, the body is byte identical
with both models and only the model named in the address differs, and when `diagnose.py` sends each
attempt to the model of its arm; and when a second session of stage 1 sends the same requests.
"""

import asyncio
import hashlib
import json
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

# isort: off
from verify_offline import RAW, SEEN, STATUS, Stub  # first: it records every connection

# isort: on
import diagnose
from ragas_judge import MAX_OUTPUT_TOKENS, RagasJudge

from tests.evaluation.judge import formats, validation
from tests.evaluation.judge.diagnostic import METRIC, TARGETS, as_sent
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, load_input
from tests.evaluation.judge.models import ARMS, MODELS
from tests.evaluation.judge.scoring import METRIC_COST
from tests.evaluation.judge.validation_cases import UNITS, build_cases


async def _sent(url: str, model: str, case: ScoringCase, metric: str) -> list[tuple[str, bytes]]:
    judge = RagasJudge(model=model, api_key="stub", gate=RequestGate(10), stub_url=url)
    RAW.clear()
    await judge.score(metric, case)
    return list(RAW)


def _differences(url: str, name: str, metric: str, case: ScoringCase) -> list[str]:
    """One metric of one case with both models."""
    one, other = (asyncio.run(_sent(url, MODELS[arm], case, metric)) for arm in ARMS)
    cost = METRIC_COST[metric]
    if (len(one), len(other)) != (cost, cost):
        return [f"{name} {metric}: {len(one)} and {len(other)} requests, not {cost}"]
    found = []
    for step, ((path, body), (path_b, body_b)) in enumerate(zip(one, other, strict=True), start=1):
        label = f"{name}, {metric}, request {step}"
        digest = hashlib.sha256(body).hexdigest()[:16]
        limit = json.loads(body).get("generationConfig", {}).get("maxOutputTokens")
        print(f"== {label}: body {digest}, identical {body == body_b}, maxOutputTokens {limit}")
        print(f"   {path} | {path_b}")
        if body != body_b:
            found.append(f"{label}: the bodies differ")
        if path == path_b or path.replace(MODELS[ARMS[0]], MODELS[ARMS[1]]) != path_b:
            found.append(f"{label}: the addresses differ in more than the model")
        if limit != MAX_OUTPUT_TOKENS:
            found.append(f"{label}: maxOutputTokens {limit}")
    return found


def _wiring(
    url: str, inputs: Path, stage: int, expected: list[str], *, second: bool = False
) -> list[str]:
    """The command itself, against the stand-in: which model each of its requests went to."""
    RAW.clear()
    with tempfile.TemporaryDirectory() as out:
        sys.argv = [
            "diagnose.py", "--compare-models", str(stage), "--inputs", str(inputs), "--out", out,
            "--model", MODELS[ARMS[0]], "--stub-url", url,
        ]  # fmt: skip
        sys.argv += ["--second-session"] if second else []
        code = diagnose.main()
        report = json.loads((Path(out) / "models.json").read_text(encoding="utf-8"))
        sheet = (Path(out) / "sheet.json").read_text(encoding="utf-8")
    sent = [next(arm for arm in ARMS if f"/{MODELS[arm]}:" in path) for path, _ in RAW]
    print(f"== diagnose.py stage {stage}: exit {code}, {len(sent)} requests, in the order of the "
          f"arms: {sent == expected}")  # fmt: skip
    found = []
    if code != 0 or sent != expected:
        found.append(f"diagnose.py stage {stage}: the model asked is not the one of the arm")
    if report["judge_model"] != MODELS or report["stage"] != stage:
        found.append(f"diagnose.py stage {stage}: the report declares {report['judge_model']}")
    if report.get("session") != (2 if second else None):
        found.append(f"diagnose.py stage {stage}: the report does not say which session it is")
    if "gemini" in sheet:
        found.append(f"diagnose.py stage {stage}: the sheet names a model")
    return found


def main() -> int:
    inputs = Path(sys.argv[1])
    server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    failures: list[str] = []
    STATUS["code"], STATUS["shape"] = 200, "good"
    for run, case_id in TARGETS:
        data = load_input(inputs / f"run-{run}.json")
        case = as_sent(next(c for c in data.cases if c.case_id == case_id))
        failures += _differences(url, case_id, METRIC, case)
    fixed = build_cases(load_input(inputs / "run-2.json"))
    for case_id, metric in UNITS:
        failures += _differences(url, case_id, metric, as_sent(fixed[case_id], metric))
    expected = [arm for _, _, arm in formats.order(ARMS) for _ in range(2)]
    failures += _wiring(url, inputs, 1, expected)
    once = list(RAW)
    failures += _wiring(url, inputs, 1, expected, second=True)
    print(f"== second session: the same requests as the first: {list(RAW) == once}")
    if list(RAW) != once:
        failures.append("the second session does not send the requests of the first")
    expected = [
        arm for _, _, metric, arm in validation.order(ARMS) for _ in range(METRIC_COST[metric])
    ]
    failures += _wiring(url, inputs, 2, expected)
    server.shutdown()
    print(f"hosts contacted or looked up: {sorted(SEEN)}")
    if not {"127.0.0.1"} >= SEEN:
        failures.append("a host other than the stub was used")
    for failure in failures:
        print(f"FAILED {failure}")
    print("all checks passed" if not failures else f"{len(failures)} checks failed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
