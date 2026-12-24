"""Gates E2 and E3 with a local stand-in of the Gemini API: no key, no cost, no network.

Run with `--network none`. Every connection, name lookup and file write of the process is recorded.
"""

import asyncio
import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

# Before the hook: creating it probes the temporary directory with a file of its own.
OUT = tempfile.mkdtemp()
SEEN: set[str] = set()
WRITTEN: set[str] = set()


def _audit(event: str, args: tuple[Any, ...]) -> None:
    if event == "socket.connect":
        address = args[1]
        SEEN.add(str(address[0]) if isinstance(address, tuple) else str(address))
    elif event == "socket.getaddrinfo" and args[0]:
        host = args[0]
        SEEN.add(host.decode() if isinstance(host, bytes) else str(host))
    elif event == "socket.sendto":
        SEEN.add(str(args[1][0]))
    elif event == "open" and isinstance(args[0], str):
        flags = args[2] if isinstance(args[2], int) else 0
        if set(str(args[1])) & set("wax+") or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            WRITTEN.add(args[0])
    elif event in ("os.mkdir", "subprocess.Popen"):
        WRITTEN.add(f"{event}: {args[0]}")


sys.addaudithook(_audit)

import httpx  # noqa: E402
from deepeval_judge import DeepEvalJudge  # noqa: E402 - after the hook, to see import traffic

from tests.evaluation.judge.gate import RequestGate  # noqa: E402
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput  # noqa: E402
from tests.evaluation.judge.transport import GatedTransport  # noqa: E402
from tests.evaluation.judge.trial import run_trial  # noqa: E402

KEY = "stub-key-must-not-appear"
STATUS: dict[str, Any] = {"code": 200, "shape": "good", "failures": 0}
HITS = {"count": 0}
SENT: list[tuple[str, dict[str, Any]]] = []


class Stub(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802 - name required by the standard library
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        HITS["count"] += 1
        SENT.append((self.path, body))
        if STATUS["failures"]:
            STATUS["failures"] -= 1
            return self._send(503, {"error": {"code": 503, "message": "busy"}})
        if STATUS["code"] != 200:
            return self._send(STATUS["code"], {"error": {"code": STATUS["code"], "message": "no"}})
        prompt = body["contents"][0]["parts"][0]["text"]
        if prompt.startswith("An answer was judged"):
            answer: dict[str, Any] = {"types": ["contradiction"]}
        else:
            answer = {"score": 3 if "ALTERADA" in prompt else 9, "reason": "stand-in"}
        if STATUS["shape"] == "wrong":
            answer = {"unexpected": "x"}
        elif STATUS["shape"] == "out of range":
            answer = {"score": 40, "reason": "x"}
        part = {"text": json.dumps(answer)}
        self._send(
            200,
            {
                "candidates": [
                    {"content": {"role": "model", "parts": [part]}, "finishReason": "STOP"}
                ],
                "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5},
            },
        )

    def _send(self, code: int, body: dict[str, Any]) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args: Any) -> None:
        return


def _case(case_id: str, answer: str = "Identifica cada fila.") -> ScoringCase:
    return ScoringCase(
        case_id,
        "answerable",
        "Que es una clave primaria?",
        [],
        answer,
        ["La clave primaria identifica cada fila."],
        "Identifica de forma unica cada fila.",
        [1],
        False,
    )


DATA = ScoringInput("g", "d", "v", "r", "s", "h", "m", "rev", "local", {}, {},
                    [_case(f"c{n:02d}") for n in range(32)], [])  # fmt: skip
PLAN = {"controls": {f"c{n:02d}": {"type": "omission", "answer": "ALTERADA"} for n in range(12)}}


async def _foreign_host_is_refused() -> bool:
    gate = RequestGate(5)
    transport = GatedTransport(gate, "127.0.0.1", {})
    try:
        await transport.handle_async_request(httpx.Request("POST", "http://example.test/x"))
    except httpx.ConnectError:
        return gate.requests == 0
    return False


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    failures: list[str] = []

    def expect(condition: bool, what: str) -> None:
        if not condition:
            failures.append(what)

    os.chdir(OUT)
    expect(asyncio.run(_foreign_host_is_refused()), "a request to another host was not refused")
    for label, code, shape, failing, cap in (
        ("normal", 200, "good", 0, 200),
        ("cap", 200, "good", 0, 5),
        ("passing error", 200, "good", 1, 200),
        ("server error", 503, "good", 0, 200),
        ("wrong shape", 200, "wrong", 0, 200),
        ("out of range", 200, "out of range", 0, 200),
    ):
        STATUS.update(code=code, shape=shape, failures=failing)
        HITS["count"] = 0
        SENT.clear()
        gate = RequestGate(cap, retry_wait_seconds=0.0)
        judge = DeepEvalJudge(model="stub-model", api_key=KEY, gate=gate, stub_url=url)
        judge.trace_path = None
        result = asyncio.run(run_trial(DATA, PLAN, judge, gate, date="d", revision="r"))
        passed = {name: item["passed"] for name, item in result["gates"].items()}
        print(f"== {label}: stub received {HITS['count']}, gate counted {gate.requests}")
        print(f"   closed: {gate.closed}; tokens: {judge.tokens}; gates: {passed}")
        expect(HITS["count"] == gate.requests, f"{label}: requests not all counted")
        expect(KEY not in json.dumps([result, judge.trace]), f"{label}: the key is in the output")
        if label == "normal":
            expect(gate.requests == 88, f"normal: {gate.requests} requests, not 88")
            expect(all(passed.values()), f"normal: gates {passed}")
            path, body = SENT[0]
            expect(path.startswith("/v1beta/"), f"normal: path {path}")
            config = body["generationConfig"]
            expect(
                (config.get("temperature"), config.get("topP"), config.get("maxOutputTokens"))
                == (0.01, 0.1, 4096),
                f"normal: config {config}",
            )
            expect("responseSchema" in config, "normal: no structure asked")
            safety = {item.get("threshold") for item in body.get("safetySettings", [])}
            expect(safety == {"OFF"}, f"normal: safety thresholds {safety}")
        elif label == "cap":
            expect(gate.requests == 5, "cap: more requests than the cap")
        elif label == "passing error":
            expect(gate.requests == 89, f"passing error: {gate.requests} requests, not 89")
        else:
            scored = result["gates"]["E4"]["scored_in_both"]
            expect(scored == 0, f"{label}: {scored} cases scored")
            limit = 6 if label == "server error" else 8  # 3 calls sent twice; 4 per pass
            expect(gate.requests <= limit, f"{label}: {gate.requests} requests")
    server.shutdown()
    written = sorted(p for p in WRITTEN if not p.startswith("/dev/"))
    print(f"files opened for writing: {written}; left in the directory: {os.listdir(OUT)}")
    expect(not written and not os.listdir(OUT), "a file was written")
    print(f"hosts contacted or looked up: {sorted(SEEN)}")
    expect({"127.0.0.1"} >= SEEN, "a host other than the stub was used")
    for failure in failures:
        print(f"FAILED {failure}")
    print("all checks passed" if not failures else f"{len(failures)} checks failed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
