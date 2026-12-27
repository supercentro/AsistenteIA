"""`score.py` against the loopback stand-in: the offline rehearsal of a pipeline run.

No key, no cost, no network. `--fail-after N` makes the stand-in refuse every request after N;
`--unusable N` makes its first N answers ones no score can be read from (empty), and
`--cut N` makes the first N end at the token limit with no content.
"""

import sys
import threading
from http.server import ThreadingHTTPServer

import diagnose
import score
from verify_offline import STATUS, Stub


class Limited(Stub):
    left: int | None = None
    unusable = 0
    cut = 0

    def do_POST(self) -> None:  # noqa: N802 - name required by the standard library
        if Limited.left is not None:
            STATUS["code"] = 200 if Limited.left > 0 else 500
            Limited.left -= 1
        STATUS["shape"] = "cut" if Limited.cut > 0 else "good"
        if Limited.cut <= 0 and Limited.unusable > 0:
            STATUS["shape"] = "empty"
            Limited.unusable -= 1
        Limited.cut -= 1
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
