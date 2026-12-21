"""Baseline (task 3.4 and the 'off means absent' requirement): every switch off."""
from eavlib import *
w = load_world(); R = Results("baseline")
S1 = w["subjects"]["EAV Bases de Datos"]; sid = S1["id"]; doc = S1["docs"]["modelo-relacional.pdf"]
t1, t2, st, out = (login(w, k) for k in ("docente1", "docente2", "alumno01", "externo1"))
s, _ = admin_login(w); R.status("B-admin", "administrator signs in with the second factor", s, 200)
ad = w["users"]["admin1"]["token"]
R.status("B-health", "health", http("GET", "/health")[0], 200)
R.status("B-401", "subjects without a token", http("GET", "/subjects")[0], 401)
off = [  # (id, who, method, path, body)
 ("B-act", t1, "GET", f"/subjects/{sid}/activity"), ("B-top", t1, "GET", f"/subjects/{sid}/activity/topics"),
 ("B-sig", t1, "GET", f"/subjects/{sid}/activity/signals"), ("B-dtop", t1, "GET", f"/subjects/{sid}/documents/{doc}/topics"),
 ("B-pq", t1, "GET", f"/subjects/{sid}/documents/{doc}/practice-questions"),
 ("B-pref", st, "GET", f"/subjects/{sid}/preferences"), ("B-prac", st, "GET", f"/subjects/{sid}/practice"),
 ("B-hist", st, "GET", f"/subjects/{sid}/practice-history"), ("B-prog", st, "GET", f"/subjects/{sid}/practice-progress"),
 ("B-rec", st, "GET", f"/subjects/{sid}/practice-recommendations"), ("B-over", st, "GET", "/users/me/practice-overview"),
 ("B-evo", st, "GET", f"/subjects/{sid}/practice-evolution/{doc}"), ("B-dash", ad, "GET", "/admin/llm-usage"),
]
for cid, tok, m, p in off:
    R.status(cid, f"{m} {p.split('/', 3)[-1] if p.count('/') > 2 else p} while its switch is off", http(m, p, tok)[0], 404)
R.status("B-put-pref", "PUT preferences while off", http("PUT", f"/subjects/{sid}/preferences", st, {})[0], (404, 422))
for cid, p in (("B-del-pref", "/users/me/preferences"), ("B-del-hist", "/users/me/practice-history")):
    R.status(cid, f"DELETE {p} keeps working while off", http("DELETE", p, st)[0], (200, 204))
R.status("B-del-subj-pref", "DELETE own preferences of a subject keeps working while off", http("DELETE", f"/subjects/{sid}/preferences", st)[0], (200, 204))
R.status("B-del-subj-hist", "DELETE own saved practice of a subject keeps working while off", http("DELETE", f"/subjects/{sid}/practice-history", st)[0], (200, 204))
s, b = http("POST", "/chat", st, {"subject_id": sid, "message": "Que es la tercera forma normal [1]?"})
R.check("B-chat", "chat answers with a source (substitute model) -> 200", s == 200 and b.get("sources"), s)
s, b = http("POST", "/chat", out, {"subject_id": sid, "message": "Que es la tercera forma normal?"})
R.status("B-chat-out", "a student not enrolled is refused by the chat", s, (403, 404))
s, _ = http("GET", f"/subjects/{sid}/documents", t1); R.status("B-docs", "teacher lists material", s, 200)
s, _ = http("GET", f"/subjects/{sid}/documents", t2); R.status("B-docs-other", "another teacher cannot list the material", s, (403, 404))
sys_exit = R.finish()
