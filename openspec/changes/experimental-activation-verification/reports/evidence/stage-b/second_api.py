#!/usr/bin/env python3
"""Temporary second API with the substitute model (task 13.21 of experimental-activation-verification, option A of B2).

Why it exists: the activity of the synthetic students must be generated WITHOUT calling Gemini. The owner's API keeps its provider;
this one is a second process of the same image and the same code (mounted read only from the same place), on the same compose
network and database, with LLM_BACKEND=fake. It has no published port, every switch off (metering included, so the dashboard
shows only real usage), and it is removed afterwards. It is reached only through `docker exec` of its own container.

Why it may share the persistent database: the figures must be visible at port 5173, which reads that database. The loader writes
only what the public chat route writes for the synthetic students (conversations, messages, cited sources), through the same
least-privilege application role as the owner's API; it runs no migration, no role change and no operator command.

Guards: the project name must be a rehearsal project (eavreal + 6 characters); the owner's project `asistenteia` is refused unless
the owner's separate authorisation is stated with EAV_OWNER_DB_AUTHORISED=yes AND --window is given. The loader refuses addresses
outside @eav.example.com / @seed.example.com, caps the plan, and stops at the first answer that is not 200.

Usage
  second_api.py start  --project P
  second_api.py load   --project P --fixture F [--plan-file PLAN.json]
  second_api.py verify --project P            (no port, fake backend, every switch off, same network)
  second_api.py stop   --project P
Prints no credential, address or question text.
"""
import argparse, json, os, re, subprocess, sys, time

ALLOWED = ("@eav.example.com", "@seed.example.com")
PLACEHOLDER_KEY = "loader-placeholder-not-a-key"
MAX_PLAN = 120

CLIENT = r'''
import json, sys, urllib.request, urllib.error, time
API = "http://127.0.0.1:8000/api/v1"
def call(method, path, token=None, body=None):
    h = {"Content-Type": "application/json"} if body is not None else {}
    if token: h["Authorization"] = "Bearer " + token
    r = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=60) as x: return x.status, json.loads(x.read() or "null")
    except urllib.error.HTTPError as e:
        return e.code, None
tokens, sent, answered = {}, 0, 0
for item in CFG["plan"]:
    u = CFG["students"][item["student"]]
    if u["email"] not in tokens:
        s, b = call("POST", "/auth/login", body={"email": u["email"], "password": u["password"]})
        if s != 200: print(f"FAIL login of student {item['student']}: {s}"); sys.exit(2)
        tokens[u["email"]] = b["access_token"]
    s, b = call("POST", "/chat", tokens[u["email"]], {"subject_id": CFG["subject_id"], "message": item["text"]})
    sent += 1
    if s != 200: print(f"FAIL chat {sent}: status {s}; stopping"); sys.exit(3)
    answered += 1
print(f"LOADED questions sent {sent}, answered {answered}, students {len(tokens)}")
'''


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, **kw)


def check_project(project, window):
    if re.fullmatch(r"eavreal[a-z0-9]{6}", project):
        return
    if project == "asistenteia":
        if window and os.environ.get("EAV_OWNER_DB_AUTHORISED") == "yes":
            return
        sys.exit("refused: the owner's project needs --window and the owner's separate authorisation (EAV_OWNER_DB_AUTHORISED=yes)")
    sys.exit("refused: not a rehearsal project")


def inspect_backend(project):
    done = run(["docker", "inspect", f"{project}-backend-1"])
    if done.returncode:
        sys.exit("the backend container of the project does not exist")
    info = json.loads(done.stdout)[0]
    env = dict(e.split("=", 1) for e in info["Config"]["Env"] if "=" in e)
    mount = next((m for m in info["Mounts"] if m["Type"] == "bind" and m["Destination"] == "/app/app"), None)
    if mount is None:
        sys.exit("the backend has no code bind mount to share")
    network = next(iter(info["NetworkSettings"]["Networks"]))
    return env, info["Config"]["Image"], mount["Source"], network


def name_of(project):
    return f"eav-loader-{project}"


def start(project, window):
    check_project(project, window)
    env, image, source, network = inspect_backend(project)
    env.update({"LLM_BACKEND": "fake", "ALLOW_FAKE_LLM": "true", "GOOGLE_API_KEY": PLACEHOLDER_KEY, "CHAT_RATE_LIMIT": "1000/minute",
                "LOGIN_RATE_LIMIT": "1000/minute", "REGISTER_RATE_LIMIT": "1000/minute", "UPLOAD_RATE_LIMIT": "1000/minute"})
    for key in list(env):
        if key.endswith("_ENABLED"):
            env[key] = "false"          # every switch off, metering included
    host = dict(os.environ); host.update(env)
    args = ["docker", "run", "-d", "--name", name_of(project), "--label", "purpose=eav-loader", "--network", network, "-v", f"{source}:/app/app:ro"]
    for key in env:
        args += ["-e", key]
    done = run([*args, image, "uvicorn", "app.main:app_factory", "--factory", "--no-proxy-headers", "--host", "127.0.0.1", "--port", "8000"], env=host)
    if done.returncode:
        sys.exit("the loader did not start")
    probe = "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health')"
    for _ in range(120):
        if run(["docker", "exec", name_of(project), "python", "-c", probe]).returncode == 0:
            print("PASS the loader API is up (no published port, fake model, every switch off)")
            return
        time.sleep(1)
    stop(project, window)
    sys.exit("the loader API did not become healthy")


def load(project, window, fixture, plan_file):
    check_project(project, window)
    fx = json.load(open(fixture, encoding="utf-8"))
    students = fx["users"]["students"]
    for u in students:
        if not u["email"].lower().endswith(ALLOWED):
            sys.exit("refused: an address outside the synthetic domains")
    if plan_file:
        plan = json.load(open(plan_file, encoding="utf-8"))
    else:  # default plan: topic of transacciones with 5 signals and 5 plain questions, then everybody asks once more
        q = fx["chat_question"]
        plan = [{"student": i, "text": "No entendi " + q} for i in range(5)] + [{"student": i, "text": q} for i in range(5, 10)] + [{"student": i, "text": "Que es " + q} for i in range(12)]
    if len(plan) > MAX_PLAN or any(not 0 <= p["student"] < len(students) for p in plan):
        sys.exit("refused: the plan is too long or names an unknown student")
    cfg = {"plan": plan, "students": students, "subject_id": fx["subject_id"]}
    source = "CFG = " + repr(cfg) + "\n" + CLIENT
    done = subprocess.run(["docker", "exec", "-i", name_of(project), "python", "-u", "-"], input=source, capture_output=True, text=True)
    print((done.stdout + done.stderr).strip()[-300:])
    sys.exit(done.returncode)


def verify(project, window):
    check_project(project, window)
    info = json.loads(run(["docker", "inspect", name_of(project)]).stdout)[0]
    env = dict(e.split("=", 1) for e in info["Config"]["Env"] if "=" in e)
    on = sorted(k for k, v in env.items() if k.endswith("_ENABLED") and v.lower() == "true")
    checks = [("no published port", not info["NetworkSettings"]["Ports"] or all(v is None for v in info["NetworkSettings"]["Ports"].values())),
              ("fake model", env.get("LLM_BACKEND") == "fake"), ("no switch on", not on), ("code mounted read only", all((m["Destination"] != "/app/app") or not m["RW"] for m in info["Mounts"])),
              ("same network as the project", f"{project}_default" in info["NetworkSettings"]["Networks"])]
    bad = 0
    for what, ok in checks:
        print(("PASS " if ok else "FAIL ") + f"loader: {what}"); bad += 0 if ok else 1
    sys.exit(1 if bad else 0)


def stop(project, window):
    check_project(project, window)
    run(["docker", "rm", "-f", name_of(project)])
    left = run(["docker", "ps", "-aq", "--filter", f"name={name_of(project)}"]).stdout.strip()
    print("PASS the loader is removed" if not left else "FAIL the loader is still there")
    sys.exit(1 if left else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["start", "load", "verify", "stop"]); ap.add_argument("--project", required=True)
    ap.add_argument("--window", action="store_true"); ap.add_argument("--fixture"); ap.add_argument("--plan-file")
    a = ap.parse_args()
    {"start": lambda: start(a.project, a.window), "load": lambda: load(a.project, a.window, a.fixture, a.plan_file),
     "verify": lambda: verify(a.project, a.window), "stop": lambda: stop(a.project, a.window)}[a.cmd]()
