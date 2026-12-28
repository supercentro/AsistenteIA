"""The two arms of the format comparison against the local stand-in: what each of them sends.

No key, no cost. Run with `--network none` and the two archived inputs:
`python verify_formats.py <directory with run-1.json and run-2.json>`.
It passes only when the two bodies of each request differ in the declaration of the output format,
and when `diagnose.py` sends each attempt in the format of its arm, both with `--compare-formats`
(faithfulness of the two inputs) and with `--validate-format` (the three metrics of the fixed cases
and controls).
"""

import asyncio
import hashlib
import json
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

# isort: off
from verify_offline import SEEN, SENT, STATUS, Stub  # first: it records every connection

# isort: on
import diagnose
from ragas_judge import RagasJudge
from ragas_schema_judge import SchemaRagasJudge

from tests.evaluation.judge import formats, validation
from tests.evaluation.judge.diagnostic import METRIC, TARGETS, as_sent
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, load_input
from tests.evaluation.judge.scoring import METRIC_COST
from tests.evaluation.judge.validation_cases import UNITS, build_cases

FORMAT_FIELDS = {
    "tools",
    "toolConfig",
    "generationConfig.responseMimeType",
    "generationConfig.responseSchema",
}


def _flat(body: dict[str, Any]) -> dict[str, Any]:
    """The body with `generationConfig` one level down, so that its fields compare one by one."""
    fields = {k: v for k, v in body.items() if k != "generationConfig"}
    config = body.get("generationConfig", {})
    return fields | {f"generationConfig.{k}": v for k, v in config.items()}


def _names(schema: Any) -> list[str]:
    """Every property name and description of a schema, in the order they are declared."""
    if isinstance(schema, list):
        return [name for item in schema for name in _names(item)]
    if not isinstance(schema, dict):
        return []
    found = [f"{k}:{v.get('description', '')}" for k, v in schema.get("properties", {}).items()]
    return found + [name for value in schema.values() for name in _names(value)]


async def _bodies(
    url: str, build: type[RagasJudge], case: ScoringCase, metric: str
) -> list[dict[str, Any]]:
    judge = build(model="stub-model", api_key="stub", gate=RequestGate(10), stub_url=url)
    SENT.clear()
    await judge.score(metric, case)
    return [body for _, body in SENT]


def _digest(body: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


def _differences(url: str, name: str, metric: str, case: ScoringCase) -> list[str]:
    """One metric of one case in both formats: what differs between the two bodies of a request."""
    control = asyncio.run(_bodies(url, RagasJudge, case, metric))
    schema = asyncio.run(_bodies(url, SchemaRagasJudge, case, metric))
    cost = METRIC_COST[metric]
    if (len(control), len(schema)) != (cost, cost):
        return [f"{name} {metric}: {len(control)} and {len(schema)} requests, not {cost}"]
    found = []
    for step, (one, other) in enumerate(zip(control, schema, strict=True), start=1):
        label = f"{name}, {metric}, request {step}"
        left, right = _flat(one), _flat(other)
        differ = sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))
        same = sorted(set(left) - set(differ))
        config = right.get("generationConfig.responseSchema")
        declared = _names(one["tools"][0]["functionDeclarations"][0]["parameters"])
        print(f"== {label}: control {_digest(one)}, schema {_digest(other)}")
        print(f"   differ: {', '.join(differ)}")
        print(f"   equal: {', '.join(same)}")
        print(f"   fields: {[n.split(':')[0] for n in _names(config)]}")
        print(f"   maxOutputTokens: {right.get('generationConfig.maxOutputTokens')}")
        if set(differ) != FORMAT_FIELDS:
            found.append(f"{label}: differs in {differ}")
        if declared != _names(config):
            found.append(f"{label}: fields {declared} and {_names(config)}")
    return found


def _wiring(url: str, inputs: Path, flag: str, report_name: str, expected: list[str]) -> list[str]:
    """The command itself, against the stand-in: which format each of its requests declared."""
    SENT.clear()
    with tempfile.TemporaryDirectory() as out:
        sys.argv = [
            "diagnose.py", flag, "--inputs", str(inputs), "--out", out,
            "--model", "stub-model", "--stub-url", url,
        ]  # fmt: skip
        code = diagnose.main()
        report = json.loads((Path(out) / f"{report_name}.json").read_text(encoding="utf-8"))
    sent = ["tools" if "tools" in body else "schema" for _, body in SENT]
    settings = report["metric_settings"]
    print(f"== diagnose.py {flag}: exit {code}, {len(sent)} requests, in the order of the arms: "
          f"{sent == expected}")  # fmt: skip
    found = []
    if code != 0 or sent != expected:
        found.append("diagnose.py: the format sent is not the one of the arm")
    declared = {arm: values.get("structured_output") for arm, values in settings.items()}
    if declared != {"tools": None, "schema": "response_schema"}:
        found.append(f"diagnose.py: the report declares {declared}")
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
    expected = [arm for _, _, arm in formats.order() for _ in range(2)]
    failures += _wiring(url, inputs, "--compare-formats", "comparison", expected)
    expected = [arm for _, _, metric, arm in validation.order() for _ in range(METRIC_COST[metric])]
    failures += _wiring(url, inputs, "--validate-format", "validation", expected)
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
