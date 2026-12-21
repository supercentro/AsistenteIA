"""Shared client and bookkeeping of the verification harness (experimental-activation-verification, stage A).
Kept outside the repository; copied to the change's reports at the end. Talks only to the disposable
stack through its published port. Synthetic accounts only: every address is in @eav.example.com."""
import json, os, subprocess, sys, time, uuid, urllib.request, urllib.error, urllib.parse, pathlib, secrets

HERE = pathlib.Path(__file__).resolve().parent
API = os.environ.get("EAV_API", "http://127.0.0.1:18000/api/v1")
DOMAIN = "@eav.example.com"
POLICY = "2026-12-v3"
STACK = ["bash", str(HERE / "stack.sh")]


def run_id():
    return (HERE / "current").read_text().strip()


def world_path():
    return HERE / "runs" / run_id() / "world.json"


def load_world():
    p = world_path()
    return json.loads(p.read_text()) if p.exists() else {"users": {}, "subjects": {}, "docs": {}}


def save_world(w):
    world_path().write_text(json.dumps(w, indent=1))


def http(method, path, token=None, body=None, files=None, params=None, raw=False):
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    headers = {}
    data = None
    if files is not None:
        boundary = "eav" + secrets.token_hex(8)
        name, content, ctype = files
        data = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n"
                f"Content-Type: {ctype}\r\n\r\n").encode() + content + f"\r\n--{boundary}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status, text = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, text = e.code, e.read()
    if raw:
        return status, text
    try:
        return status, json.loads(text) if text else None
    except ValueError:
        return status, text.decode("utf-8", "replace")


def stack(*args, stdin=None):
    done = subprocess.run([*STACK, *args], input=stdin, capture_output=True, text=True)
    return done.returncode, (done.stdout + done.stderr)


def sql(query):
    code, out = stack("sql", query)
    if code:
        raise SystemExit("sql failed")
    return [line.split("|") for line in out.strip().splitlines() if line]


def login(world, key):
    u = world["users"][key]
    s, b = http("POST", "/auth/login", body={"email": u["email"], "password": u["password"]})
    if s != 200 or "access_token" not in (b or {}):
        raise SystemExit(f"login of {key} failed: {s}")
    u["token"] = b["access_token"]
    return u["token"]


class Results:
    """Prints PASS/FAIL lines and keeps them in results/<suite>.jsonl (no secrets, no addresses)."""
    def __init__(self, suite):
        self.suite, self.rows = suite, []
        self.path = HERE / "results" / f"{suite}.jsonl"

    def check(self, cid, desc, cond, detail=""):
        ok = bool(cond)
        self.rows.append({"suite": self.suite, "id": cid, "desc": desc, "ok": ok, "detail": str(detail)[:200]})
        print(("PASS " if ok else "FAIL ") + f"{cid} {desc}" + ("" if ok or not detail else f" [{detail}]"))
        return ok

    def status(self, cid, desc, got, want, detail=""):
        want = want if isinstance(want, (tuple, list, set)) else (want,)
        return self.check(cid, f"{desc} -> {'/'.join(map(str, want))}", got in want, f"got {got}" + (f" {detail}" if detail else ""))

    def finish(self):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in self.rows))
        bad = [r for r in self.rows if not r["ok"]]
        print(f"## {self.suite}: {len(self.rows) - len(bad)} passed, {len(bad)} failed")
        return len(bad)


def totp(secret_b32, at=None):
    import base64, hashlib, hmac, struct
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8))
    counter = int((at or time.time()) // 30)
    mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    o = mac[-1] & 15
    return f"{(struct.unpack('>I', mac[o:o+4])[0] & 0x7fffffff) % 1000000:06d}"


def admin_login(world, key="admin1"):
    """Signs the administrator in with the second step. A code is accepted once (replay protection), so a token is
    reused while it is fresh and a new sign-in waits for the next 30 s window when the last code was used in this one."""
    u = world["users"][key]
    if u.get("token") and time.time() - u.get("token_at", 0) < 600:
        return 200, {"access_token": u["token"]}
    for attempt in range(3):
        s, b = http("POST", "/auth/login", body={"email": u["email"], "password": u["password"]})
        if s != 200 or not b.get("mfa_required"):
            return s, b
        s, b2 = http("POST", "/auth/mfa/verify", body={"challenge": b["challenge"], "code": totp(u["totp"])})
        if s == 200:
            u["token"], u["token_at"] = b2["access_token"], time.time()
            return s, b2
        time.sleep(31 - (time.time() % 30) + 1)
    return s, b2


def shift_days(n):
    """Fixture time travel on the DISPOSABLE database only: the aggregates cover whole ended weeks, so the activity made
    'now' is moved n days into the past together with the approvals, keeping the order between them."""
    q = (f"update messages set created_at = created_at - interval '{int(n)} days'; "
         f"update conversations set created_at = created_at - interval '{int(n)} days'; "
         f"update student_metrics_eligibility set approved_at = approved_at - interval '{int(n)} days'")
    code, out = stack("sql", q)
    if code:
        raise SystemExit("shift failed: " + out[-200:])


def operator_students(world, op, keys):
    emails = "".join(world["users"][k]["email"] + "\n" for k in keys)
    return stack("cli", op, "--emails-stdin", stdin=emails)


def ask(world, key, subject_name, text, conversation=None):
    sid = world["subjects"][subject_name]["id"]
    body = {"subject_id": sid, "message": text}
    if conversation:
        body["conversation_id"] = conversation
    if not world["users"][key].get("token"):
        login(world, key)
    return http("POST", "/chat", world["users"][key]["token"], body)
