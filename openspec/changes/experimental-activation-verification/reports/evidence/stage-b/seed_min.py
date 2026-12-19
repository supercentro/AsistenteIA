"""Minimal synthetic world for the rehearsal on the real compose files (task 13.20). Standard library only.
Usage: seed_min.py <fixture.json> <material.pdf> <api-base> -- <operator command prefix...>
The operator prefix runs `python -m app.cli` in the CLI service of the TEMPORARY project. Addresses end in @eav.example.com.
Creates one teacher, one administrator (second step enrolled), one student with consent, one subject with one ready document.
Prints no credential; the fixture file (outside the repository) keeps them for the smoke script."""
import json, re, secrets, subprocess, sys, time, urllib.error, urllib.request

fixture_path, pdf_path, api = sys.argv[1], sys.argv[2], sys.argv[3].rstrip("/")
cli = sys.argv[sys.argv.index("--") + 1:]
POLICY = "2026-12-v3"


def http(method, path, token=None, body=None, files=None):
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
        try:
            return e.code, json.loads(raw or "null")
        except ValueError:
            return e.code, None


def operator(*args, stdin=None):
    done = subprocess.run([*cli, *args], input=stdin, capture_output=True, text=True, timeout=120)
    return done.returncode, done.stdout + done.stderr


def login(email, password):
    s, b = http("POST", "/auth/login", body={"email": email, "password": password})
    assert s == 200 and "access_token" in b, f"login failed {s}"
    return b["access_token"]


def need(cond, what):
    print(("PASS " if cond else "FAIL ") + what)
    if not cond:
        sys.exit(1)


users = {k: {"email": f"{k}@eav.example.com", "password": "pw-" + secrets.token_hex(10), "name": n} for k, n in (("docente1", "Docente 1"), ("admin1", "Administrador 1"), *((f"alumno{i:02d}", f"Estudiante {i:02d}") for i in range(1, 13)))}
for key, cmd in (("docente1", "create-teacher"), ("admin1", "create-admin")):
    u = users[key]
    code, out = operator(cmd, "--email", u["email"], "--name", u["name"], "--password-stdin", stdin=u["password"] + "\n")
    need(code == 0, f"{cmd} {key}")
code, out = operator("admin-mfa-enroll", "--email", users["admin1"]["email"])
m = re.search(r"Secret, Base32 \(shown once\): ([A-Z2-7]+)", out)
need(code == 0 and bool(m), "administrator second step enrolled (secret kept only in the fixture file)")
users["admin1"]["totp"] = m.group(1)
for key in sorted(k for k in users if k.startswith("alumno")):
    u = users[key]
    s, b = http("POST", "/auth/register", body={"name": u["name"], "email": u["email"], "password": u["password"]})
    need(s == 201, f"{key} registered")
    u["token"] = login(u["email"], u["password"])
    s, _ = http("POST", "/users/me/consent", u["token"], {"consent_version": POLICY}); need(s == 200, f"{key} accepts {POLICY}")
tt = login(users["docente1"]["email"], users["docente1"]["password"])
s, b = http("POST", "/subjects", tt, {"name": "EAV Bases de Datos"}); need(s == 201, "subject created"); sid = b["id"]
s, b = http("POST", f"/subjects/{sid}/documents", tt, files=("transacciones.pdf", open(pdf_path, "rb").read())); need(s == 202, "document uploaded"); did = b["id"]
for key in sorted(k for k in users if k.startswith("alumno")):
    s, _ = http("POST", f"/subjects/{sid}/enrollments", tt, {"student_email": users[key]["email"]}); need(s == 201, f"{key} enrolled")
u = users["alumno04"]
deadline, status = time.time() + 240, None
while time.time() < deadline:
    s, b = http("GET", f"/subjects/{sid}/documents", tt)
    items = b if isinstance(b, list) else (b or {}).get("items", [])
    status = {d["filename"]: d["status"] for d in items}
    if status and all(v in ("ready", "failed") for v in status.values()):
        break
    time.sleep(3)
need(bool(status) and all(v == "ready" for v in status.values()), "document processed by the worker")
fx = {"users": {"teacher": {k: users["docente1"][k] for k in ("email", "password")}, "student": {k: u[k] for k in ("email", "password")},
                "students": [{k: users[key][k] for k in ("email", "password")} for key in sorted(k for k in users if k.startswith("alumno"))],
                "admin": {k: users["admin1"][k] for k in ("email", "password", "totp")}},
      "subject_id": sid, "document_id": did, "subject_name": "EAV Bases de Datos",
      "chat_question": "Que propiedades cumple una transaccion y como se confirma o se deshace [1]?"}
open(fixture_path, "w", encoding="utf-8").write(json.dumps(fx))
print("fixture written (no credential printed)")
