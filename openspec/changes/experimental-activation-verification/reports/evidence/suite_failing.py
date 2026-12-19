"""Task 2.2: the failing run. Read-only checks 'the authorised role is served' for every functionality, run with every
switch off, BEFORE any switch is turned on: each must fail (the route answers 404). The denied-case checks must pass already."""
from eavlib import *
w = load_world(); R = Results("failing-run")
S1 = w["subjects"]["EAV Bases de Datos"]; sid = S1["id"]; doc = S1["docs"]["modelo-relacional.pdf"]
t1, t2, st, out = (login(w, k) for k in ("docente1", "docente2", "alumno01", "externo1"))
admin_login(w); ad = w["users"]["admin1"]["token"]
serves = [
 ("F-1", "activity: the owning teacher reads it", t1, "GET", f"/subjects/{sid}/activity"),
 ("F-2", "topics: the owning teacher reads the ranking", t1, "GET", f"/subjects/{sid}/activity/topics"),
 ("F-2b", "topics: the owning teacher reads a document's topics", t1, "GET", f"/subjects/{sid}/documents/{doc}/topics"),
 ("F-3", "signals: the owning teacher reads them", t1, "GET", f"/subjects/{sid}/activity/signals"),
 ("F-5", "preferences: an enrolled student reads them", st, "GET", f"/subjects/{sid}/preferences"),
 ("F-6", "practice questions: the owning teacher lists them", t1, "GET", f"/subjects/{sid}/documents/{doc}/practice-questions"),
 ("F-7", "student practice: an enrolled student lists the documents", st, "GET", f"/subjects/{sid}/practice"),
 ("F-8", "history: a student reads their saved practice", st, "GET", f"/subjects/{sid}/practice-history"),
 ("F-9", "progress: a student reads it", st, "GET", f"/subjects/{sid}/practice-progress"),
 ("F-10", "adaptive recommendations: a student reads them", st, "GET", f"/subjects/{sid}/practice-recommendations"),
 ("F-12", "dashboard: the administrator reads the usage", ad, "GET", "/admin/llm-usage"),
]
for cid, desc, tok, m, p in serves:
    R.status(cid, desc, http(m, p, tok)[0], 200)
# denied cases that must already hold, switch on or off
R.status("F-d1", "activity: a student is refused (403)", http("GET", f"/subjects/{sid}/activity", st)[0], 403)
R.status("F-d2", "activity: an anonymous caller is refused (401)", http("GET", f"/subjects/{sid}/activity")[0], 401)
R.status("F-d3", "activity: the administrator is refused", http("GET", f"/subjects/{sid}/activity", ad)[0], (403, 404))
R.status("F-d4", "dashboard: a teacher is refused", http("GET", "/admin/llm-usage", t1)[0], (403, 404))
R.status("F-d5", "dashboard: anonymous refused (401)", http("GET", "/admin/llm-usage")[0], 401)
R.finish()
