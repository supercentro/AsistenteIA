"""Synthetic data of stage A (tasks 4.1 and 4.2): 2 teachers, 1 administrator, 12 students enrolled in two subjects,
1 outsider student, 4 padder students (F8 vector), 3 subjects with synthetic PDFs. Goes through the public API and the
operator commands only; refuses any address outside the reserved domain. No approval is done here."""
import secrets, sys, time
from eavlib import *

w = load_world()
R = Results("seed")


def addr(key):
    a = f"{key}{DOMAIN}"
    assert a.endswith("@eav.example.com"), a
    return a


def account(key, role, name):
    if key in w["users"]:
        return
    pw = "pw-" + secrets.token_hex(10)
    w["users"][key] = {"email": addr(key), "password": pw, "role": role, "name": name}


for k in ("docente1", "docente2"):
    account(k, "teacher", "Docente " + k[-1])
account("admin1", "admin", "Administrador 1")
students = [f"alumno{n:02d}" for n in range(1, 13)]
extra = ["externo1"] + [f"relleno{n}" for n in range(1, 5)]
for k in students + extra:
    account(k, "student", "Estudiante " + k)

# operator accounts through the CLI role (password on stdin)
for key, cmd in (("docente1", "create-teacher"), ("docente2", "create-teacher"), ("admin1", "create-admin")):
    u = w["users"][key]
    if u.get("created"):
        continue
    code, out = stack("cli", cmd, "--email", u["email"], "--name", u["name"], "--password-stdin", stdin=u["password"] + "\n")
    R.check(f"4.1-{key}", f"{cmd} {key}", code == 0, out[-120:] if code else "")
    u["created"] = code == 0

# the administrator's second factor (shown once by the command): kept only in the run's file, never printed
import re
adm = w["users"]["admin1"]
if not adm.get("totp"):
    code, out = stack("cli", "admin-mfa-enroll", "--email", adm["email"])
    m = re.search(r"Secret, Base32 \(shown once\): ([A-Z2-7]+)", out)
    adm["totp"] = m.group(1) if (code == 0 and m) else None
    R.check("4.1-admin-mfa", "enrol the administrator's second factor", bool(adm["totp"]), "" if adm["totp"] else out[-100:])

for key in students + extra:
    u = w["users"][key]
    if u.get("created"):
        continue
    s, b = http("POST", "/auth/register", body={"name": u["name"], "email": u["email"], "password": u["password"]})
    u["created"] = s == 201
    u["id"] = (b or {}).get("id")
    R.status(f"4.1-{key}", f"register {key}", s, 201)

# teachers log in; students log in and accept the current policy version (task 4.2)
for key in ("docente1", "docente2"):
    login(w, key)
for key in students + extra:
    login(w, key)
    s, b = http("POST", "/users/me/consent", w["users"][key]["token"], {"consent_version": POLICY})
    R.status(f"4.2-{key}", f"{key} accepts {POLICY}", s, 200)

# subjects and material
def subject(owner, name):
    if name in w["subjects"]:
        return w["subjects"][name]
    s, b = http("POST", "/subjects", w["users"][owner]["token"], {"name": name})
    R.status("4.1-subject", f"create {name}", s, 201)
    w["subjects"][name] = {"id": b["id"], "owner": owner, "docs": {}}
    return w["subjects"][name]

S1 = subject("docente1", "EAV Bases de Datos")
S2 = subject("docente1", "EAV Redes")
S3 = subject("docente2", "EAV Otra materia")
for sub, files in ((S1, ["modelo-relacional.pdf", "transacciones.pdf", "indices.pdf"]), (S2, ["redes.pdf"]), (S3, ["redes.pdf"])):
    for f in files:
        if f in sub["docs"]:
            continue
        content = (HERE / "material" / f).read_bytes()
        s, b = http("POST", f"/subjects/{sub['id']}/documents", w["users"][sub["owner"]]["token"], files=(f, content, "application/pdf"))
        R.status("4.1-upload", f"upload {f}", s, 202)
        sub["docs"][f] = b["id"]
deadline = time.time() + 240
for sub in (S1, S2, S3):
    while time.time() < deadline:
        s, b = http("GET", f"/subjects/{sub['id']}/documents", w["users"][sub["owner"]]["token"])
        items = b if isinstance(b, list) else (b or {}).get("items", [])
        st = {d["filename"]: d["status"] for d in items}
        if st and all(v in ("ready", "failed") for v in st.values()):
            break
        time.sleep(3)
    R.check("4.1-ready", f"documents of a subject processed: {st}", st and all(v == "ready" for v in st.values()), st)

# enrolments: 12 students in S1 and S2, the 4 padders in S1 (enrolled by their teacher), the outsider nowhere
for sub in (S1, S2):
    for key in students + (extra[1:] if sub is S1 else []):
        s, b = http("POST", f"/subjects/{sub['id']}/enrollments", w["users"][sub["owner"]]["token"], {"student_email": w["users"][key]["email"]})
        if s != 409:
            R.status("4.1-enrol", f"enrol {key}", s, 201)
for key in ("alumno01",):
    s, _ = http("POST", f"/subjects/{S3['id']}/enrollments", w["users"]["docente2"]["token"], {"student_email": w["users"][key]["email"]})
save_world(w)
R.finish()
