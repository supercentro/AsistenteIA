"""Gates G2 and G3 with a local stand-in of the Gemini API: no key, no cost, no network.

Run with `--network none`. Every connection and name lookup of the process is recorded.
"""

import asyncio
import json
import sys
import threading
import time
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

SEEN: set[str] = set()


def _audit(event: str, args: tuple[Any, ...]) -> None:
    if event == "socket.connect":
        address = args[1]
        SEEN.add(str(address[0]) if isinstance(address, tuple) else str(address))
    elif event == "socket.getaddrinfo" and args[0]:
        host = args[0]
        SEEN.add(host.decode() if isinstance(host, bytes) else str(host))


sys.addaudithook(_audit)

import httpx  # noqa: E402
import ragas_judge  # noqa: E402 - after the hook, to see import-time traffic
from ragas_judge import GatedTransport, RagasJudge  # noqa: E402

from tests.evaluation.judge.gate import RequestGate  # noqa: E402
from tests.evaluation.judge.inputs import ScoringCase, ScoringInput  # noqa: E402
from tests.evaluation.judge.scoring import METRICS, run_scoring  # noqa: E402

STATUS = {"code": 200, "shape": "good", "failures": 0}
HITS = {"count": 0}
SENT: list[tuple[str, dict[str, Any]]] = []
RAW: list[tuple[str, bytes]] = []  # the address and the exact bytes of each request


def _arguments(request: str) -> dict[str, Any]:
    """A value of the schema the request asks for, recognised by its field names."""
    if "noncommittal" in request:
        return {"question": "Que es una clave primaria?", "noncommittal": 0}
    claim = "La clave primaria identifica cada fila."
    half = STATUS["shape"] == "half"  # two claims of which the second is not found
    if "claims" in request and "verdict" not in request:
        return {"claims": [claim] * (2 if half else 1)}
    if "verdict" in request:
        item = {"statement": "La clave primaria identifica cada fila.", "reason": "ok"}
        verdicts = [1, 0] if half else [1]
        return {"statements": [{**item, "verdict": v} for v in verdicts]}
    return {"statements": ["La clave primaria identifica cada fila."]}


class Stub(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802 - name required by the standard library
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        body = raw.decode("utf-8")
        HITS["count"] += 1
        if STATUS["shape"] == "slow":
            time.sleep(3)
        if STATUS["failures"]:  # a passing failure: the next request is answered
            STATUS["failures"] -= 1
            return self._send(503, {"error": {"code": 503, "message": "busy"}})
        if STATUS["code"] != 200:
            return self._send(STATUS["code"], {"error": {"code": STATUS["code"], "message": "no"}})
        request = json.loads(body)
        SENT.append((self.path, request))
        RAW.append((self.path, raw))
        schema = json.dumps(
            [request.get("tools"), request.get("generationConfig", {}).get("responseSchema")]
        )
        arguments = self.answer(request, schema)
        if STATUS["shape"] == "empty":
            arguments = {
                k: (0 if k == "noncommittal" else [] if k != "question" else "") for k in arguments
            }
        elif STATUS["shape"] == "wrong":
            arguments = {"unexpected": "x"}
        if request.get("tools"):
            name = request["tools"][0]["functionDeclarations"][0]["name"]
            part = {"functionCall": {"name": name, "args": arguments}}
        else:
            part = {"text": json.dumps(arguments)}
        if STATUS["shape"] == "cut":  # the whole token limit spent and nothing returned
            return self._send(
                200,
                {
                    "candidates": [{"content": {}, "finishReason": "MAX_TOKENS"}],
                    "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4092},
                },
            )
        self._send(
            200,
            {
                "candidates": [
                    {"content": {"role": "model", "parts": [part]}, "finishReason": "STOP"}
                ],
                "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5},
            },
        )

    def answer(self, request: dict[str, Any], schema: str) -> dict[str, Any]:
        return _arguments(schema)

    def _send(self, code: int, body: dict[str, Any]) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args: Any) -> None:
        return


CASE = ScoringCase(
    "a1",
    "answerable",
    "Que es una clave primaria?",
    [],
    "Identifica cada fila [1].",
    ["La clave primaria identifica cada fila."],
    "Identifica de forma unica cada fila.",
    [1],
    False,
)


# Relevancy is 1 only if the standalone form, the question the stub "guesses", is the one used.
FOLLOW_UP = ScoringCase(
    "f1",
    "follow_up",
    "Y esa para que sirve?",
    [{"role": "user", "content": "Pregunta anterior sobre tablas"}],
    "Identifica cada fila.",
    ["La clave primaria identifica cada fila."],
    "Identifica de forma unica cada fila.",
    [1],
    False,
    "Que es una clave primaria?",
)


async def _follow_up(url: str, case: ScoringCase) -> tuple[list[bool], dict[str, float | None]]:
    """Which requests carry the earlier turns, and what each metric gives."""
    gate = RequestGate(100)
    judge = RagasJudge(model="stub-model", api_key="stub", gate=gate, stub_url=url)
    data = ScoringInput("g", "d", "v", "r", "s", "h", "m", "rev", "local", {}, {}, [case], [])
    SENT.clear()
    report = await run_scoring(data, judge, gate, date="d", revision="r")
    carried = ["Pregunta anterior" in json.dumps(body) for _, body in SENT]
    return carried, report.cases[0].scores


async def _foreign_host_is_refused() -> bool:
    gate = RequestGate(5)
    transport = GatedTransport(gate, "127.0.0.1", {})
    try:
        await transport.handle_async_request(httpx.Request("POST", "http://example.test/x"))
    except httpx.ConnectError:
        return gate.requests == 0
    return False


async def _run(
    url: str, cap: int
) -> tuple[dict[str, str], RequestGate, dict[str, int], list[dict[str, Any]]]:
    gate = RequestGate(cap, retry_wait_seconds=0.0)
    judge = RagasJudge(model="stub-model", api_key="stub", gate=gate, stub_url=url)
    outcomes: dict[str, str] = {}
    for metric in METRICS:
        before = gate.requests
        try:
            value = await judge.score(metric, CASE)
            outcomes[metric] = f"score {value:.2f} in {gate.requests - before} requests"
        except Exception as error:  # noqa: BLE001 - the outcome is what is being checked
            outcomes[metric] = f"{type(error).__name__} after {gate.requests - before} requests"
    return outcomes, gate, judge.tokens, judge.trace


async def _sent_answers(url: str) -> None:
    """The three metrics of one case through the scorer, which prepares what the judge reads."""
    gate = RequestGate(100)
    judge = RagasJudge(model="stub-model", api_key="stub", gate=gate, stub_url=url)
    data = ScoringInput("g", "d", "v", "r", "s", "h", "m", "rev", "local", {}, {}, [CASE], [])
    await run_scoring(data, judge, gate, date="d", revision="r")


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    failures: list[str] = []

    def expect(condition: bool, what: str) -> None:
        if not condition:
            failures.append(what)

    scenarios = (
        ("normal", 200, "good", 100),
        ("cap", 200, "good", 3),
        ("passing error", 200, "good", 100),
        ("server error", 503, "good", 100),
        ("empty outputs", 200, "empty", 100),
        ("wrong shape", 200, "wrong", 100),
        ("no answer in time", 200, "slow", 100),
    )
    expect(asyncio.run(_foreign_host_is_refused()), "a request to another host was not refused")
    for label, status, shape, cap in scenarios:
        STATUS["code"], STATUS["shape"], HITS["count"] = status, shape, 0
        STATUS["failures"] = 1 if label == "passing error" else 0
        ragas_judge.TIMEOUT_MS = 1000 if shape == "slow" else 60_000
        SENT.clear()
        outcomes, gate, tokens, trace = asyncio.run(_run(url, cap))
        print(f"== {label}: stub received {HITS['count']}, gate counted {gate.requests}")
        print(f"   closed: {gate.closed}; tokens: {tokens}")
        for metric, outcome in outcomes.items():
            print(f"   {metric}: {outcome}")
        scored = [m for m, o in outcomes.items() if o.startswith("score")]
        expect(HITS["count"] == gate.requests, f"{label}: requests not all counted")
        if label == "normal":
            expect(len(scored) == 3 and gate.requests == 5, "normal: 3 scores in 5 requests")
            path, body = SENT[0]
            expect(path.startswith("/v1beta/"), f"normal: path {path}")
            sent = body.get("generationConfig", {}).get("maxOutputTokens")
            expect(sent == 4096, f"normal: maxOutputTokens sent as {sent}")
            config = body["generationConfig"]
            expect(
                (config.get("temperature"), config.get("topP"))
                == (ragas_judge.TEMPERATURE, ragas_judge.TOP_P),
                f"normal: sampling sent as {config}",
            )
            safety = {item.get("threshold") for item in body.get("safetySettings", [])}
            expect(safety == {"OFF"}, f"normal: safety thresholds {safety}")
            expect(tokens == {"input": 50, "output": 25}, f"normal: tokens {tokens}")
            expect(
                all(entry["requests"][0]["finish_reason"] == "STOP" for entry in trace),
                "normal: finish reason not traced",
            )
        elif label == "passing error":
            expect(len(scored) == 3 and gate.requests == 6, "passing error: 3 scores, 1 retry")
            statuses = [r.get("status") for r in trace[0]["requests"]]
            expect(statuses[:2] == [503, 200], f"passing error: traced {statuses}")
        elif label == "cap":
            expect(gate.requests == 3, "cap: more requests than the cap")
        else:
            expect(not scored, f"{label}: a number was reported: {scored}")
            if status == 200 and shape != "slow":  # an answer, however bad, is not retried
                expect(gate.requests <= 3, f"{label}: {gate.requests} requests")
        if label == "server error":
            expect(trace[0]["requests"][0].get("status") == 503, "server error: status not traced")
        if label in ("server error", "no answer in time"):
            # Three calls, each sent twice.
            expect(gate.requests == 6, f"{label}: {gate.requests} requests, not 6")
            expect("3 failed calls" in str(gate.closed), f"{label}: {gate.closed}")
    time.sleep(4)  # the slow requests above finish late and would be captured below
    STATUS["code"], STATUS["shape"], STATUS["failures"] = 200, "good", 0
    SENT.clear()
    asyncio.run(_sent_answers(url))
    marked = ["[1]" in json.dumps(body) for _, body in SENT]
    # Faithfulness (2 requests) reads the marker; relevancy and coverage (3) do not.
    print(f"requests that carry the citation marker: {marked}")
    expect(len(marked) == 5 and marked[0] and not any(marked[2:]), f"markers: {marked}")
    # Coverage looks for the reference's claims in the answer, never the other way round.
    split, check = (json.dumps(body, ensure_ascii=False) for _, body in SENT[3:5])
    expect("de forma unica" in split and "Identifica cada fila." not in split, "coverage: split")
    expect("Identifica cada fila." in check, "coverage: answer not the context")
    STATUS["shape"] = "half"
    outcomes, gate, _, _ = asyncio.run(_run(url, 100))
    STATUS["shape"] = "good"
    print(f"half of the reference found: {outcomes['reference_coverage']}")
    expect(outcomes["reference_coverage"] == "score 0.50 in 2 requests", "coverage: share")
    carried, scores = asyncio.run(_follow_up(url, FOLLOW_UP))
    print(f"follow-up: requests with the earlier turns {carried}; scores {scores}")
    expect(len(carried) == 5 and carried[0] and not any(carried[1:]), f"follow-up: {carried}")
    relevancy = scores["answer_relevancy"]
    expect(relevancy is not None and relevancy > 0.99, f"follow-up relevancy: {relevancy}")
    carried, scores = asyncio.run(_follow_up(url, replace(FOLLOW_UP, standalone=None)))
    expect(len(carried) == 4 and scores["answer_relevancy"] is None, "follow-up without standalone")
    server.shutdown()
    print(f"hosts contacted or looked up: {sorted(SEEN)}")
    expect({"127.0.0.1"} >= SEEN, "a host other than the stub was used")
    for failure in failures:
        print(f"FAILED {failure}")
    print("all checks passed" if not failures else f"{len(failures)} checks failed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
