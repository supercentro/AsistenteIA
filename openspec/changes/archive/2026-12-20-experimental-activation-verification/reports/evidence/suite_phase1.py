"""Phase 1 (tasks 5.1, 5.2): teacher activity and the operator's eligibility, switch `activity` on."""
import json, uuid
from eavlib import *
w = load_world(); R = Results("phase1-activity")
SUB = "EAV Bases de Datos"; sid = w["subjects"][SUB]["id"]
t1 = login(w, "docente1"); t2 = login(w, "docente2")
real = [f"alumno{n:02d}" for n in range(1, 13)]; padders = [f"relleno{n}" for n in range(1, 5)]
Q = "Como elimina redundancia la normalizacion y que es la tercera forma normal [1]?"

def read():
    s, b = http("GET", f"/subjects/{sid}/activity", t1)
    R.status("1-read", "owning teacher reads the activity", s, 200)
    return b or {}

def counts(b):
    return [q["count"] for q in b.get("questions", []) if q["count"] is not None]

def everyone_asks(keys, n=1):
    for k in keys:
        for _ in range(n):
            s, b = ask(w, k, SUB, Q)
            if s != 200:
                R.status("1-ask", f"{k} asks", s, 200)

# --- the switch and its denied cases
b = read()
R.check("1-shape", "minimum group is 5 and the window is whole ended weeks", b.get("minimum_group") == 5 and b["window"]["weeks"] == 12, b.get("window"))
R.check("1-enrolled", "enrolled_students counts every enrolled student (16)", b.get("enrolled_students") == 16, b.get("enrolled_students"))
st = login(w, "alumno01"); out = login(w, "externo1")
R.status("1-d-student", "a student is refused", http("GET", f"/subjects/{sid}/activity", st)[0], 403)
R.status("1-d-anon", "an anonymous caller is refused", http("GET", f"/subjects/{sid}/activity")[0], 401)
R.status("1-d-other", "a teacher who does not own the subject is refused", http("GET", f"/subjects/{sid}/activity", t2)[0], (403, 404))
admin_login(w); R.status("1-d-admin", "the administrator is refused", http("GET", f"/subjects/{sid}/activity", w["users"]["admin1"]["token"])[0], (403, 404))
R.status("1-d-window", "a reversed window is a validation error, never a 500", http("GET", f"/subjects/{sid}/activity", t1, params={"start": "2026-12-01", "end": "2026-11-01"})[0], (400, 422))
R.status("1-d-gran", "a granularity other than week is a validation error", http("GET", f"/subjects/{sid}/activity", t1, params={"granularity": "day"})[0], (400, 422))
R.status("1-d-long", "13 ended weeks is a validation error", http("GET", f"/subjects/{sid}/activity", t1, params={"start": "2026-09-01", "end": "2026-12-06"})[0], (400, 422))
R.status("1-d-nosubj", "a subject that does not exist answers 404", http("GET", f"/subjects/{uuid.uuid4()}/activity", t1)[0], 404)

# --- R0: nobody is approved; everybody asks; the old activity can never count
everyone_asks(real + padders)
shift_days(14)
b = read()
R.check("1-r0", "nobody approved: active students withheld and no weekly figure", b["active_students"] is None and not counts(b), (b["active_students"], counts(b)))
R.check("1-r0-rates", "nobody approved: the rates are withheld", b["no_material_rate"] is None and b["no_cited_source_rate"] is None)

# --- R1: four approved students and the four padders (F8): 8 'active' accounts, 4 eligible
code, out_ = operator_students(w, "approve-student", real[:4]); R.check("1-ap4", "operator approves four students", code == 0, out_[:80])
everyone_asks(real[:4], 2); everyone_asks(real[4:] + padders)
shift_days(14)
b = read()
R.check("1-r1", "four approved: still withheld although 16 accounts asked (padders and unapproved do not count)", b["active_students"] is None and not counts(b), (b["active_students"], counts(b)))
R.check("1-r1-enrolled", "enrolled_students does not reveal who is approved (still 16)", b["enrolled_students"] == 16)

# --- R2: a fifth approved student
code, _ = operator_students(w, "approve-student", [real[4]]); R.check("1-ap5", "operator approves the fifth", code == 0)
everyone_asks(real[:5], 2); everyone_asks(real[5:] + padders)
shift_days(14)
b = read()
R.check("1-r2", "five approved: the group appears (active students = 5)", b["active_students"] == 5, b["active_students"])
R.check("1-r2-week", "exactly one week reaches the minimum group and counts its 10 questions", counts(b) == [10], counts(b))
R.check("1-r2-enrolled", "enrolled_students unchanged (16)", b["enrolled_students"] == 16)
R.check("1-r2-nolist", "no student, e-mail or id in the body", not any(k in json.dumps(b) for k in ("@", "student_id", "email")))

# --- revocation and re-approval (the approval time restarts)
code, _ = operator_students(w, "revoke-student", [real[4]]); R.check("1-rev", "operator revokes the fifth", code == 0)
b = read(); R.check("1-rev-read", "after the revocation the figures are withheld again", b["active_students"] is None and not counts(b), b["active_students"])
code, _ = operator_students(w, "approve-student", [real[4]]); R.check("1-reap", "operator approves the fifth again", code == 0)
b = read(); R.check("1-reap-read", "the earlier activity of that student does not count after a new approval", b["active_students"] is None, b["active_students"])
everyone_asks([real[4]], 2); shift_days(14)
b = read(); R.check("1-reap-ask", "activity after the new approval counts again", b["active_students"] == 5, b["active_students"])

# --- the audit of the operator commands and the privileges of the roles
rows = sql("select operation, count(*) from operator_audit_events where operation like 'eligibility_%' group by 1 order by 1")
R.check("1-audit", "one audit row per change (adds 6, deletes 1)", rows == [["eligibility_add", "6"], ["eligibility_del", "1"]], rows)
R.check("1-audit-noemail", "no e-mail in the audit rows", sql("select count(*) from operator_audit_events where operation like 'eligibility_%' and operator_audit_events::text like '%@%'") == [["0"]])
R.finish()
save_world(w)
