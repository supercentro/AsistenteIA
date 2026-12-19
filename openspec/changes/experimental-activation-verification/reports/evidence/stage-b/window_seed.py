"""Stage B, block A (tasks 13.3 and 13.4): the synthetic world on the owner's stack. Standard library only.
Usage: window_seed.py <world.json> <material-dir> <api-base> -- <operator command prefix...>
The world file lives OUTSIDE the repository and keeps the credentials; nothing secret and no address is printed.
Creates 2 teachers (operator command), 12 students (public API, with the current consent), 3 subjects with their material and the
enrolments. Every address ends in @seed.example.com (refused otherwise). Resumable: what the world file already records is skipped.
The public limits of the application (5 registrations and 10 logins a minute) are respected by pacing, and a 429 is waited out."""
import json, secrets, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

world_path, material, api = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].rstrip("/")
cli = sys.argv[sys.argv.index("--") + 1:]
DOMAIN, POLICY = "@seed.example.com", "2026-12-v3"
world = json.loads(world_path.read_text(encoding="utf-8")) if world_path.exists() else {"users": {}, "subjects": {}}


def save():
    world_path.write_text(json.dumps(world), encoding="utf-8")


def http(method, path, token=None, body=None, files=None):
    for _ in range(6):
        headers, data = {}, None
        if files:
            boundary = "eav" + secrets.token_hex(8)
            name, content = files
            data = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: application/pdf\r\n\r\n').encode() + content + f"\r\n--{boundary}--\r\n".encode()
            headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif body is not None:
            data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            with urllib.request.urlopen(urllib.request.Request(api + path, data=data, method=method, headers=headers), timeout=60) as r:
                return r.status, json.loads(r.read() or "null")
        except urllib.error.HTTPError as e:
            raw = e.read()
            if e.code == 429:  # the application's own limiter: wait as told and try again
                time.sleep(min(int(e.headers.get("Retry-After", "30")), 70) + 1)
                continue
            try:
                return e.code, json.loads(raw or "null")
            except ValueError:
                return e.code, None
    return 429, None


bad = 0
def need(ok, what):
    global bad
    print(("PASS " if ok else "FAIL ") + what)
    bad += 0 if ok else 1
    if not ok:
        save(); sys.exit(1)


def account(key, role, name):
    if key not in world["users"]:
        world["users"][key] = {"email": key + DOMAIN, "password": "pw-" + secrets.token_hex(12), "role": role, "name": name}
    assert world["users"][key]["email"].endswith(DOMAIN)
    return world["users"][key]


def login(key):
    u = world["users"][key]
    s, b = http("POST", "/auth/login", body={"email": u["email"], "password": u["password"]})
    need(s == 200 and "access_token" in (b or {}), f"login {key}")
    u["token"] = b["access_token"]


teachers, students = ["teacher01", "teacher02"], [f"student{n:02d}" for n in range(1, 13)]
for k in teachers:
    u = account(k, "teacher", "Docente sintetico " + k[-2:])
    if not u.get("created"):
        done = subprocess.run([*cli, "create-teacher", "--email", u["email"], "--name", u["name"], "--password-stdin"], input=u["password"] + "\n", capture_output=True, text=True, timeout=180)
        u["created"] = done.returncode == 0
        save(); need(u["created"], f"create-teacher {k}")
for k in students:
    u = account(k, "student", "Estudiante sintetico " + k[-2:])
    if not u.get("created"):
        s, b = http("POST", "/auth/register", body={"name": u["name"], "email": u["email"], "password": u["password"]})
        u["created"] = s == 201
        save(); need(s == 201, f"register {k}")
        time.sleep(13)  # 5 registrations a minute
for k in teachers + students:
    login(k); time.sleep(7)  # 10 logins a minute
    if k in students and not world["users"][k].get("consent"):
        s, _ = http("POST", "/users/me/consent", world["users"][k]["token"], {"consent_version": POLICY})
        need(s == 200, f"{k} accepts {POLICY}"); world["users"][k]["consent"] = True
save()
SUBJECTS = (("[EAV] Bases de Datos", "teacher01", ["modelo-relacional.pdf", "transacciones.pdf", "indices.pdf"]),
            ("[EAV] Redes", "teacher01", ["redes.pdf"]), ("[EAV] Otra materia", "teacher02", ["redes.pdf"]))
for name, owner, files in SUBJECTS:
    sub = world["subjects"].get(name)
    if not sub:
        s, b = http("POST", "/subjects", world["users"][owner]["token"], {"name": name})
        need(s == 201, f"create subject {name}"); sub = world["subjects"][name] = {"id": b["id"], "owner": owner, "docs": {}}
    for f in files:
        if f not in sub["docs"]:
            s, b = http("POST", f"/subjects/{sub['id']}/documents", world["users"][owner]["token"], files=(f, (material / f).read_bytes()))
            need(s == 202, f"upload {f} to {name}"); sub["docs"][f] = b["id"]
    save()
deadline = time.time() + 600
for name, owner, _ in SUBJECTS:
    sub = world["subjects"][name]
    while time.time() < deadline:
        s, b = http("GET", f"/subjects/{sub['id']}/documents", world["users"][owner]["token"])
        items = b if isinstance(b, list) else (b or {}).get("items", [])
        st = {d["filename"]: d["status"] for d in items}
        if st and all(v in ("ready", "failed") for v in st.values()):
            break
        time.sleep(4)
    need(bool(st) and all(v == "ready" for v in st.values()), f"documents of {name} processed: {sorted(set(st.values()))}")
for name, owner, _ in SUBJECTS[:2]:
    for k in students:
        s, _ = http("POST", f"/subjects/{world['subjects'][name]['id']}/enrollments", world["users"][owner]["token"], {"student_email": world["users"][k]["email"]})
        need(s in (201, 409), f"enrol {k} in {name}")
s, _ = http("POST", f"/subjects/{world['subjects']['[EAV] Otra materia']['id']}/enrollments", world["users"]["teacher02"]["token"], {"student_email": world["users"]["student01"]["email"]})
need(s in (201, 409), "enrol student01 in the other teacher's subject")
for u in world["users"].values():
    u.pop("token", None)
save()
print(f"DONE {len(teachers)} teachers, {len(students)} students, {len(SUBJECTS)} subjects")
