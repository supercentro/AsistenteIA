"""Phase 6 (tasks 10.x): all twelve switches on, then the rollback rehearsal of design D8."""
from eavlib import *
import json
w = load_world(); R = Results("phase6-all-on-and-rollback")
SUB = "EAV Bases de Datos"; S = w["subjects"][SUB]; sid = S["id"]
admin_login(w); ad = w["users"]["admin1"]["token"]
t1, st = login(w, "docente1"), login(w, "alumno04")
routes = [("teacher", t1, f"/subjects/{sid}/activity"), ("teacher", t1, f"/subjects/{sid}/activity/topics"), ("teacher", t1, f"/subjects/{sid}/activity/signals"),
          ("student", st, f"/subjects/{sid}/preferences"), ("student", st, f"/subjects/{sid}/practice"), ("student", st, f"/subjects/{sid}/practice-history"),
          ("student", st, f"/subjects/{sid}/practice-progress"), ("student", st, f"/subjects/{sid}/practice-recommendations"), ("student", st, "/users/me/practice-overview"),
          ("admin", ad, "/admin/llm-usage")]
for role, tok, p in routes:
    R.status(f"7-on-{p.split('/')[-1]}", f"all on: {role} reads {p.split('/', 3)[-1]}", http("GET", p, tok)[0], 200)
counts = lambda: [sql(f"select count(*) from {t}")[0][0] for t in ("student_subject_preferences", "practice_questions", "practice_attempts", "practice_attempt_answers", "student_metrics_eligibility", "llm_usage_events")]
R.status("7-chat", "the chat answers with all twelve on", ask(w, "alumno03", SUB, "Que es una clave primaria [1]?")[0], 200)
before = counts(); R.check("7-data", "data of the switches exists before the rollback", all(int(c) > 0 for c in before[:5]), before)
shot = {p: http("GET", p, tok)[1] for _, tok, p in routes if p.endswith("/practice-progress")}
# --- rollback: every switch off (the stack script recreates only api and frontend)
code, out = stack("flags")
R.check("7-off", "all switches off (api and frontend recreated)", code == 0, out[-80:])
admin_login(w); ad = w["users"]["admin1"]["token"]; t1, st = login(w, "docente1"), login(w, "alumno04")
tok_of = {"teacher": t1, "student": st, "admin": ad}
for role, _, p in routes:
    R.status(f"7-off-{p.split('/')[-1]}", f"all off: {role} reads {p.split('/', 3)[-1]}", http("GET", p, tok_of[role])[0], 404)
R.check("7-keep", "nothing was deleted by the rollback (same counts)", counts() == before, (before, counts()))
R.status("7-chat-off", "the chat keeps answering with every switch off", ask(w, "alumno03", SUB, "Que es una clave primaria [1]?")[0], 200)
s, _ = http("PUT", f"/subjects/{sid}/preferences", st, {"answer_length": "brief"}); R.status("7-off-write", "writing a preference is not possible while off", s, 404)
R.status("7-off-del-pref", "deleting preferences still works while off", http("DELETE", f"/subjects/{sid}/preferences", st)[0], (200, 204))
R.status("7-off-del-hist", "deleting saved practice still works while off", http("DELETE", f"/subjects/{sid}/practice-history", st)[0], (200, 204))
R.status("7-off-del-all", "deleting all saved practice still works while off", http("DELETE", "/users/me/practice-history", st)[0], (200, 204))
# --- back on: the data is served again
code, out = stack("flags", *"activity topics signals recommendations preferences questions practice history progress adaptive metering dashboard".split())
R.check("7-on-again", "all twelve on again", code == 0)
admin_login(w); ad = w["users"]["admin1"]["token"]; t1 = login(w, "docente1"); tok_of = {"teacher": t1, "student": login(w, "alumno04"), "admin": ad}
for role, _, p in routes:
    R.status(f"7-back-{p.split('/')[-1]}", f"on again: {role} reads {p.split('/', 3)[-1]}", http("GET", p, tok_of[role])[0], 200)
R.finish(); save_world(w)
