"""The two arms of the format comparison against the local stand-in: what each of them sends.

No key, no cost. Run with `--network none` and the two archived inputs:
`python verify_formats.py <directory with run-1.json and run-2.json>`.
It passes only when the two bodies of each request differ in the declaration of the output format,
and when `diagnose.py --compare-formats` sends each attempt in the format of its arm.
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

from tests.evaluation.judge import formats
from tests.evaluation.judge.diagnostic import METRIC, TARGETS, as_sent
from tests.evaluation.judge.gate import RequestGate
from tests.evaluation.judge.inputs import ScoringCase, load_input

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


async def _bodies(url: str, build: type[RagasJudge], case: ScoringCase) -> list[dict[str, Any]]:
    judge = build(model="stub-model", api_key="stub", gate=RequestGate(10), stub_url=url)
    SENT.clear()
    await judge.score(METRIC, case)
    return [body for _, body in SENT]


def _digest(body: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


def _wiring(url: str, inputs: Path) -> list[str]:
    """The command itself, against the stand-in: which format each of its requests declared."""
    SENT.clear()
    with tempfile.TemporaryDirectory() as out:
        sys.argv = [
            "diagnose.py", "--compare-formats", "--inputs", str(inputs), "--out", out,
            "--model", "stub-model", "--stub-url", url,
        ]  # fmt: skip
        code = diagnose.main()
        report = json.loads((Path(out) / "comparison.json").read_text(encoding="utf-8"))
    sent = ["tools" if "tools" in body else "schema" for _, body in SENT]
    expected = [arm for _, _, arm in formats.order() for _ in range(2)]
    settings = report["metric_settings"]
    print(f"== diagnose.py: exit {code}, {len(sent)} requests, in the order of the arms: "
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
        control = asyncio.run(_bodies(url, RagasJudge, case))
        schema = asyncio.run(_bodies(url, SchemaRagasJudge, case))
        if (len(control), len(schema)) != (2, 2):
            failures.append(f"{case_id}: {len(control)} and {len(schema)} requests, not 2 and 2")
            continue
        for step, one, other in zip(("statements", "verdicts"), control, schema, strict=True):
            left, right = _flat(one), _flat(other)
            differ = sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))
            print(f"== {case_id}, {step}: control {_digest(one)}, schema {_digest(other)}")
            print(f"   differ: {', '.join(differ)}")
            same = sorted(set(left) - set(differ))
            print(f"   equal: {', '.join(same)}")
            config = right.get("generationConfig.responseSchema")
            declared = _names(one["tools"][0]["functionDeclarations"][0]["parameters"])
            print(f"   fields: {[n.split(':')[0] for n in _names(config)]}")
            print(f"   maxOutputTokens: {right.get('generationConfig.maxOutputTokens')}")
            if set(differ) != FORMAT_FIELDS:
                failures.append(f"{case_id}, {step}: differs in {differ}")
            if declared != _names(config):
                failures.append(f"{case_id}, {step}: fields {declared} and {_names(config)}")
    failures += _wiring(url, inputs)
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
