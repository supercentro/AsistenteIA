#!/usr/bin/env python3
"""Stage B smoke check (task 13.18 of experimental-activation-verification).

Standalone: standard library only, no dependency on the disposable harness. It talks to the public API (and, for the
browser-only switch, to the page the frontend serves) and, to count model calls, runs ONE read-only command that the
operator provides. Synthetic accounts only.

Usage
  smoke_b.py init                 record the start of the window: the counter now (the baseline); the calls used are counted from it
  smoke_b.py check <switch> <on|off>   one check of one switch: <on> expects the route to answer, <off> expects 404
  smoke_b.py calls                print the provider calls used so far against the budget
  smoke_b.py check ratelimit      the real login rate limit (gate F-3, TD-115 item 4): see below

Gate F-3 (design D14). `check metering on` also asserts the main flow of the product with the real provider: the synthetic
student's answer is not the controlled "no material" one, has text and carries at least one source (the teacher's upload and
the enrolment are made by the loader before the window). `check ratelimit` is the real 429 of the APPLICATION login limiter
(LOGIN_RATE_LIMIT, 10/minute by default), not a provider 429: it sends wrong-password logins for ONE synthetic address that
does not exist until the first 429, asserts the earlier answers were 401, that Retry-After is an integer of 1..120 seconds
and that a response to a browser origin allows that origin and exposes it (Access-Control-Allow-Origin and -Expose-Headers; the expose header alone is sent even to a refused origin), asserts that no provider call was counted,
and waits for the limit to lift. It locks every login from this address for about a minute. It takes no switch and no budget.
SMOKE_CORS_ORIGIN is the browser origin to present (default: SMOKE_WEB).

Switch 12 without the second step: the owner enrols the administrator and keeps the secret (the agent never sees it), so the
fixture has no "totp". `check dashboard` then asserts, in BOTH states, that an anonymous caller gets 401 and a teacher 403
(the guards come before the switch); the switch itself is proved by the environment read-back of activate-switch.sh and the
200 of the page is checked by the owner in the browser. With a "totp" (disposable stacks) the 200/404 check is made too.

Switches: metering activity topics signals recommendations preferences questions practice history progress adaptive dashboard

Environment (nothing is read from the repository)
  SMOKE_API          API base, default http://127.0.0.1:8000/api/v1 (host must be 127.0.0.1 or localhost)
  SMOKE_WEB          frontend base, default http://127.0.0.1:5173 (same host rule)
  SMOKE_FIXTURE      JSON file OUTSIDE the repository: {"users": {"teacher": {"email","password"}, "student": {...},
                     "admin": {"email","password","totp"}}, "subject_id", "document_id", "subject_name",
                     "chat_question"}  The question MUST be answerable from the subject's material: a question that
                     retrieves nothing gets the controlled "no material" answer WITHOUT a model call, so nothing is metered.
                     The "totp" secret is optional and only needed for the dashboard; it is never printed.
  SMOKE_STATE        JSON file OUTSIDE the repository written by `init` (default: next to the fixture, `.smoke-state.json`)
  SMOKE_CALLS_CMD    a command that prints ONE integer: the provider calls recorded so far in llm_usage_events (all time;
                     read-only; backend = 'gemini' on the owner's stack). It takes no argument: the metering rounds
                     `occurred_at` to the hour, so a count by timestamp would miss the calls; the script subtracts the
                     baseline that `init` recorded.
  SMOKE_ALLOW_UNMETERED_CHAT=1 allows `check metering off` (it sends a chat; disposable stack with the substitute model only)
  SMOKE_TOTAL_BUDGET default 40; SMOKE_STEP_BUDGET default 10 (design D12)

Exit status: 0 all checks passed, 1 a check failed, 3 the call budget was reached (nothing else is run).
Every address in the fixture must end in @eav.example.com or @seed.example.com; anything else is refused before any request.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_DOMAINS = ("@eav.example.com", "@seed.example.com")
LOCAL_HOSTS = ("127.0.0.1", "localhost")
SWITCHES = "metering activity topics signals recommendations preferences questions practice history progress adaptive dashboard".split()
EXIT_FAIL, EXIT_BUDGET = 1, 3
MAX_LOGIN_PROBES = 25  # the default limit is 10 a minute; more than this means the limit is not the real one
TOTAL_BUDGET = int(os.environ.get("SMOKE_TOTAL_BUDGET", "40"))
STEP_BUDGET = int(os.environ.get("SMOKE_STEP_BUDGET", "10"))
API = os.environ.get("SMOKE_API", "http://127.0.0.1:8000/api/v1").rstrip("/")
WEB = os.environ.get("SMOKE_WEB", "http://127.0.0.1:5173").rstrip("/")
# Browser-only switch: the value that the page receives is read from the module that defines it (Vite dev server).
PAGE_MODULE = "/src/lib/features.ts"
PAGE_VARIABLE = "VITE_TEACHER_RECOMMENDATIONS_ENABLED"


def die(message: str, code: int = EXIT_FAIL) -> "None":
    print(f"FAIL {message}")
    sys.exit(code)


def require_local(url: str, what: str) -> None:
    host = urllib.parse.urlparse(url).hostname
    if host not in LOCAL_HOSTS:
        die(f"{what} must point at 127.0.0.1 or localhost, got a different host")


def load_fixture() -> dict:
    path = os.environ.get("SMOKE_FIXTURE")
    if not path:
        die("SMOKE_FIXTURE is required (a JSON file outside the repository)")
    repo_marker = Path(path).resolve()
    if any(part in (".git", "openspec") for part in repo_marker.parts):
        die("the fixture file must live outside the repository")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for label, entry in data.get("users", {}).items():
        for user in entry if isinstance(entry, list) else [entry]:
            if not str(user.get("email", "")).lower().endswith(ALLOWED_DOMAINS):
                die(f"account '{label}' is outside the synthetic domains; nothing was sent")
    return data


def state_path(fixture_path: str) -> Path:
    return Path(os.environ.get("SMOKE_STATE") or Path(fixture_path).with_name(".smoke-state.json"))


def request(method: str, path: str, token: str | None = None, body: dict | None = None, base: str | None = None) -> tuple[int, object]:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request((base or API) + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            status, text = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read()
    try:
        return status, (json.loads(text) if text else None)
    except ValueError:
        return status, text.decode("utf-8", "replace")


def raw_post(path: str, body: dict, origin: str | None = None) -> tuple[int, dict[str, str]]:
    """POST without following anything: the status and the response headers (lower-cased names)."""
    headers = {"Content-Type": "application/json"}
    if origin:
        headers["Origin"] = origin
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(), method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.status, {k.lower(): v for k, v in response.headers.items()}
    except urllib.error.HTTPError as error:
        error.read()
        return error.code, {k.lower(): v for k, v in error.headers.items()}


def check_ratelimit(report: "Report", state: dict) -> None:
    """The real 429 of the application login limiter (gate F-3). One synthetic address, no account behind it."""
    origin = os.environ.get("SMOKE_CORS_ORIGIN") or WEB
    probe = "ratelimit-probe" + ALLOWED_DOMAINS[1]
    before = calls_since(state)
    earlier: list[int] = []
    limited: dict[str, str] | None = None
    for _ in range(MAX_LOGIN_PROBES):
        status, headers = raw_post("/auth/login", {"email": probe, "password": "wrong-password-value"}, origin)
        if status == 429:
            limited = headers
            break
        earlier.append(status)
    report.check("ratelimit: a 429 arrives within the probes", limited is not None, f"statuses {sorted(set(earlier))}")
    report.check("ratelimit: the answers before the 429 are 401, never a 5xx", set(earlier) <= {401}, f"statuses {sorted(set(earlier))}")
    wait = 0
    if limited is not None:
        raw = limited.get("retry-after", "")
        wait = int(raw) if re.fullmatch(r"\d{1,3}", raw) else 0
        report.check("ratelimit: Retry-After is an integer of 1..120 seconds", 1 <= wait <= 120, f"value '{raw}'")
        exposed = [part.strip().lower() for part in limited.get("access-control-expose-headers", "").split(",")]
        allowed = limited.get("access-control-allow-origin", "") in (origin, "*")
        report.check("ratelimit: the browser origin may read Retry-After (allowed origin and Access-Control-Expose-Headers)", allowed and "retry-after" in exposed, f"origin {origin}, allowed {allowed}")
    report.check("ratelimit: no provider call was counted", calls_since(state) == before, f"counted {calls_since(state) - before}")
    time.sleep(wait + 2)
    status, _ = raw_post("/auth/login", {"email": probe, "password": "wrong-password-value"}, origin)
    report.check("ratelimit: after the wait the limit is lifted (401, not 429)", status == 401, f"status {status}")


def totp(secret_b32: str) -> str:
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8))
    mac = hmac.new(key, struct.pack(">Q", int(time.time() // 30)), hashlib.sha1).digest()
    offset = mac[-1] & 15
    return f"{(struct.unpack('>I', mac[offset:offset + 4])[0] & 0x7FFFFFFF) % 1000000:06d}"


def login(user: dict) -> str:
    status, body = request("POST", "/auth/login", body={"email": user["email"], "password": user["password"]})
    if status == 200 and isinstance(body, dict) and body.get("mfa_required"):
        if not user.get("totp"):
            die("the administrator needs the second step and the fixture has no totp secret")
        for _ in range(3):
            status, verified = request("POST", "/auth/mfa/verify", body={"challenge": body["challenge"], "code": totp(user["totp"])})
            if status == 200:
                return verified["access_token"]
            time.sleep(31 - (time.time() % 30) + 1)  # a code is accepted once: wait for the next window
        die("the second step was refused three times")
    if status != 200 or not isinstance(body, dict) or "access_token" not in body:
        die(f"login failed with status {status}")
    return body["access_token"]


def calls_total() -> int:
    command = os.environ.get("SMOKE_CALLS_CMD")
    if not command:
        die("SMOKE_CALLS_CMD is required: the counter of provider calls")
    done = subprocess.run(command.split(), capture_output=True, text=True, timeout=60)
    out = done.stdout.strip().splitlines()
    if done.returncode != 0 or not out or not re.fullmatch(r"\d+", out[-1].strip()):
        die("the call counter did not print one integer; stopping before anything is sent")
    return int(out[-1].strip())


def calls_since(state: dict) -> int:
    return calls_total() - state["baseline"]


def guard_budget(state: dict, step_start: int | None = None) -> int:
    used = calls_since(state)
    if used >= TOTAL_BUDGET:
        die(f"BUDGET reached: {used} provider calls of {TOTAL_BUDGET}; nothing more is sent", EXIT_BUDGET)
    if step_start is not None and used - step_start >= STEP_BUDGET:
        die(f"BUDGET of the step reached: {used - step_start} of {STEP_BUDGET}", EXIT_BUDGET)
    return used


class Report:
    def __init__(self) -> None:
        self.failed = 0
        self.total = 0

    def check(self, name: str, ok: bool, detail: str = "") -> None:
        self.total += 1
        self.failed += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + name + ("" if ok or not detail else f" [{detail}]"))


def route_for(name: str, fx: dict, tokens: dict) -> tuple[str, str]:
    sid, did = fx["subject_id"], fx["document_id"]
    return {
        "activity": (tokens["teacher"], f"/subjects/{sid}/activity"),
        "topics": (tokens["teacher"], f"/subjects/{sid}/activity/topics"),
        "signals": (tokens["teacher"], f"/subjects/{sid}/activity/signals"),
        "preferences": (tokens["student"], f"/subjects/{sid}/preferences"),
        "questions": (tokens["teacher"], f"/subjects/{sid}/documents/{did}/practice-questions"),
        "practice": (tokens["student"], f"/subjects/{sid}/practice"),
        "history": (tokens["student"], f"/subjects/{sid}/practice-history"),
        "progress": (tokens["student"], "/users/me/practice-overview"),
        "adaptive": (tokens["student"], f"/subjects/{sid}/practice-recommendations"),
        "dashboard": (tokens.get("admin"), "/admin/llm-usage"),
    }[name]


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return EXIT_FAIL
    require_local(API, "SMOKE_API")
    require_local(WEB, "SMOKE_WEB")
    fx = load_fixture()
    spath = state_path(os.environ["SMOKE_FIXTURE"])
    cmd = argv[0]
    if cmd == "init":
        spath.write_text(json.dumps({"baseline": calls_total(), "at": datetime.now(timezone.utc).isoformat()}), encoding="utf-8")
        print(f"PASS window start recorded; budget {TOTAL_BUDGET} calls in total, {STEP_BUDGET} per step")
        return 0
    if not spath.exists():
        die("run `init` first: the counter needs the start of the window")
    state = json.loads(spath.read_text(encoding="utf-8"))
    if cmd == "calls":
        used = calls_since(state)
        print(f"provider calls since the start of the window: {used} of {TOTAL_BUDGET}")
        return 0 if used < TOTAL_BUDGET else EXIT_BUDGET
    if cmd == "check" and argv[1:] == ["ratelimit"]:
        report = Report()
        guard_budget(state)
        check_ratelimit(report, state)
        print(f"## smoke ratelimit: {report.total - report.failed} passed, {report.failed} failed")
        return EXIT_FAIL if report.failed else 0
    if cmd != "check" or len(argv) != 3 or argv[1] not in SWITCHES or argv[2] not in ("on", "off"):
        die("usage: check <switch> <on|off>  |  check ratelimit")
    name, want_on = argv[1], argv[2] == "on"
    report = Report()
    start = guard_budget(state)
    if name == "metering":
        if not want_on and os.environ.get("SMOKE_ALLOW_UNMETERED_CHAT") != "1":
            die("refused: a chat with metering off would call the provider without the counter seeing it (set SMOKE_ALLOW_UNMETERED_CHAT=1 on a disposable stack only)")
        token = login(fx["users"]["student"])
        before = start
        status, body = request("POST", "/chat", token, {"subject_id": fx["subject_id"], "message": fx["chat_question"]})
        report.check("metering: the chat answers", status == 200, f"status {status}")
        if want_on:
            answer = body if isinstance(body, dict) else {}
            report.check(
                "main flow (F-3): an answer with text and at least one source, not the no-material reply",
                bool(str(answer.get("answer", "")).strip()) and answer.get("no_material") is False and len(answer.get("sources") or []) >= 1,
                f"no_material {answer.get('no_material')}, sources {len(answer.get('sources') or [])}",
            )
        time.sleep(1)
        delta = calls_since(state) - before
        expected = 1 if want_on else 0
        report.check(f"metering {'on' if want_on else 'off'}: {expected} provider call(s) counted for one answer", delta == expected, f"counted {delta}")
        guard_budget(state, before)
    elif name == "recommendations":
        status, text = request("GET", PAGE_MODULE, base=WEB)
        found = re.search(rf'"{PAGE_VARIABLE}"\s*:\s*"(true|false)"', text if isinstance(text, str) else "")
        value = found.group(1) if found else "absent"
        report.check(
            f"recommendations {'on' if want_on else 'off'}: the page receives {PAGE_VARIABLE}",
            value == ("true" if want_on else "false") or (not want_on and value == "absent"),
            f"page module status {status}, value {value}",
        )
    else:
        tokens = {"teacher": login(fx["users"]["teacher"]), "student": login(fx["users"]["student"])}
        if name == "dashboard":
            admin = fx["users"].get("admin")
            if admin and admin.get("totp"):
                tokens["admin"] = login(admin)
            # the guards come before the switch: these two hold in both states, and need no administrator session
            status, _ = request("GET", "/admin/llm-usage")
            report.check("dashboard: an anonymous caller gets 401", status == 401, f"status {status}")
            status, _ = request("GET", "/admin/llm-usage", tokens["teacher"])
            report.check("dashboard: a teacher gets 403", status == 403, f"status {status}")
            if "admin" not in tokens:
                print("NOTE no second-step secret in the fixture: the switch is proved by the environment read-back and the 200 is checked by the owner in the browser")
                print(f"## smoke {name} {argv[2]}: {report.total - report.failed} passed, {report.failed} failed")
                return EXIT_FAIL if report.failed else 0
        token, path = route_for(name, fx, tokens)
        status, _ = request("GET", path, token)
        report.check(f"{name} {'on' if want_on else 'off'}: route answers {200 if want_on else 404}", status == (200 if want_on else 404), f"status {status}")
    print(f"## smoke {name} {argv[2]}: {report.total - report.failed} passed, {report.failed} failed")
    return EXIT_FAIL if report.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
