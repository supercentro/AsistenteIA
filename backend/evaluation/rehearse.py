"""`score.py` against the loopback stand-in: the offline rehearsal of a pipeline run.

No key, no cost, no network. `--fail-after N` makes the stand-in refuse every request after N;
`--unusable N` makes its first N answers ones no score can be read from (empty), and
`--cut N` makes the first N end at the token limit with no content. `--oracle expected|accepting`
(format validation and stage 2 of the model comparison) answers the listed claims of each case,
see `rehearse_validation.py`. `--cut-model NAME` cuts every answer asked of that model.
"""

import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import diagnose
import rehearse_validation
import score
from verify_offline import STATUS, Stub

from tests.evaluation.judge.inputs import ScoringCase, load_input
from tests.evaluation.judge.validation_cases import build_cases


class Limited(Stub):
    left: int | None = None
    unusable = 0
    cut = 0
    oracle: str | None = None
    cut_model: str | None = None
    cases: dict[str, ScoringCase] = {}

    def answer(self, request: dict[str, Any], schema: str) -> dict[str, Any]:
        if Limited.oracle is None:
            return super().answer(request, schema)
        text = "".join(
            part.get("text", "")
            for content in request.get("contents", [])
            for part in content.get("parts", [])
        )
        return rehearse_validation.answer(text, schema, Limited.cases, Limited.oracle)

    def do_POST(self) -> None:  # noqa: N802 - name required by the standard library
        if Limited.left is not None:
            STATUS["code"] = 200 if Limited.left > 0 else 500
            Limited.left -= 1
        STATUS["shape"] = "cut" if Limited.cut > 0 else "good"
        if Limited.cut <= 0 and Limited.unusable > 0:
            STATUS["shape"] = "empty"
            Limited.unusable -= 1
        Limited.cut -= 1
        if Limited.cut_model and f"/{Limited.cut_model}:" in self.path:
            STATUS["shape"] = "cut"
        super().do_POST()


def main() -> int:
    arguments = sys.argv[1:]
    if "--fail-after" in arguments:
        at = arguments.index("--fail-after")
        Limited.left = int(arguments[at + 1])
        del arguments[at : at + 2]
    if "--unusable" in arguments:
        at = arguments.index("--unusable")
        Limited.unusable = int(arguments[at + 1])
        del arguments[at : at + 2]
    if "--cut" in arguments:
        at = arguments.index("--cut")
        Limited.cut = int(arguments[at + 1])
        del arguments[at : at + 2]
    if "--cut-model" in arguments:
        at = arguments.index("--cut-model")
        Limited.cut_model = arguments[at + 1]
        del arguments[at : at + 2]
    if "--oracle" in arguments:
        at = arguments.index("--oracle")
        Limited.oracle = arguments[at + 1]
        del arguments[at : at + 2]
        inputs = Path(arguments[arguments.index("--inputs") + 1])
        Limited.cases = build_cases(load_input(inputs / "run-2.json"))
    script, name = score, "score.py"
    if arguments[:1] == ["diagnose"]:
        script, name, arguments = diagnose, "diagnose.py", arguments[1:]
    server = ThreadingHTTPServer(("127.0.0.1", 0), Limited)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    sys.argv = [name, *arguments, "--stub-url", f"http://127.0.0.1:{server.server_port}"]
    try:
        return int(script.main())
    finally:
        server.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
