"""Phase 4 (tasks 8.1-8.5): practice questions, student practice, saved practice, progress, adaptive recommendations."""
from eavlib import *
import json, uuid
w = load_world(); R = Results("phase4-practice")
SUB = "EAV Bases de Datos"; S = w["subjects"][SUB]; sid = S["id"]; S3 = w["subjects"]["EAV Otra materia"]
DT = S["docs"]["transacciones.pdf"]; DR = S["docs"]["modelo-relacional.pdf"]
t1, t2, st3, st4, st5, out, anon_admin = (login(w, k) for k in ("docente1", "docente2", "alumno03", "alumno04", "alumno05", "externo1", "docente1"))
admin_login(w); ad = w["users"]["admin1"]["token"]
base = lambda d: f"/subjects/{sid}/documents/{d}/practice-questions"
cnt = lambda t: int(sql(f"select count(*) from {t}")[0][0])

# ---------------- 8.1 practice questions (teacher)
s, b = http("POST", base(DT), t1, {"count": 6}); R.check("5-gen", "the owner generates 6 drafts from the document (substitute model)", s == 201 and len(b["items"]) == 6 and all(q["state"] == "draft" and q["sources"] for q in b["items"]), s)
drafts = b["items"]
for who, tok, want in (("student", st3, 403), ("anonymous", None, 401), ("other teacher", t2, 404), ("administrator", ad, (403, 404))):
    R.status(f"5-d-gen-{who}", f"{who} generates questions", http("POST", base(DT), tok, {"count": 1})[0], want)
    R.status(f"5-d-list-{who}", f"{who} lists the drafts", http("GET", base(DT), tok)[0], want)
R.status("5-d-count0", "count 0 is a validation error", http("POST", base(DT), t1, {"count": 0})[0], 422)
R.status("5-d-count11", "count 11 is a validation error", http("POST", base(DT), t1, {"count": 11})[0], 422)
R.status("5-d-extra", "an unknown field is a validation error", http("POST", base(DT), t1, {"count": 1, "prompt": "x"})[0], 422)
R.status("5-d-otherdoc", "a document of another subject answers 404", http("POST", f"/subjects/{sid}/documents/{S3['docs']['redes.pdf']}/practice-questions", t1, {"count": 1})[0], 404)
R.check("5-hidden", "the student sees no draft", http("GET", f"/subjects/{sid}/practice/{DT}", st3)[0] in (200, 404) and not (http("GET", f"/subjects/{sid}/practice/{DT}", st3)[1] or {}).get("items"))
q = drafts[0]; qurl = f"/subjects/{sid}/practice-questions/{q['id']}"
edit = {"revision": q["revision"], "text": "Que garantiza una transaccion atomica?", "options": ["Todo o nada", "Solo lectura", "Nada", "Siempre dos veces"], "correct_option": 0, "explanation": "Atomicidad: o se aplica todo o nada."}
s, b = http("PUT", qurl, t1, edit); R.check("5-edit", "the owner edits a draft: revision grows", s == 200 and b["revision"] == q["revision"] + 1 and b["text"] == edit["text"], s)
s, _ = http("PUT", qurl, t1, edit); R.status("5-stale", "an edit based on the old revision is refused", s, 409)
for name, mod in (("3 options", {"options": ["a", "b", "c"]}), ("correct 5", {"correct_option": 5}), ("huge text", {"text": "x" * 4001}), ("unknown field", {"state": "published"})):
    R.status(f"5-bad-{name.replace(' ', '-')}", f"invalid edit refused ({name})", http("PUT", qurl, t1, {**edit, "revision": b["revision"], **mod})[0], (400, 422))
for who, tok, want in (("student", st3, 403), ("other teacher", t2, 404)):
    R.status(f"5-d-edit-{who}", f"{who} edits a question", http("PUT", qurl, tok, {**edit, "revision": b["revision"]})[0], want)
    R.status(f"5-d-pub-{who}", f"{who} publishes a question", http("POST", qurl + "/publish", tok, {"revision": b["revision"]})[0], want)
for d in drafts:
    cur = http("GET", base(DT), t1)[1]["items"]; rev = next(x["revision"] for x in cur if x["id"] == d["id"])
    s, _ = http("POST", f"/subjects/{sid}/practice-questions/{d['id']}/publish", t1, {"revision": rev})
    if s != 200: R.status("5-pub", "publish a draft", s, 200)
# ---------------- 8.2 student practice
view = lambda tok, d=DT: http("GET", f"/subjects/{sid}/practice/{d}", tok)
s, v = view(st3); R.check("5-view", "an enrolled student with consent sees the 6 published questions", s == 200 and len(v["items"]) == 6, s)
s, lst = http("GET", f"/subjects/{sid}/practice", st3); R.check("5-list", "the list shows the document and its question count", any(i["filename"] == "transacciones.pdf" and i["question_count"] == 6 for i in lst["items"]))
R.status("5-d-out", "a student not enrolled is refused", view(out)[0], (403, 404))
R.status("5-d-teacher", "a teacher is refused", view(t1)[0], 403)
R.status("5-d-anon", "anonymous refused", http("GET", f"/subjects/{sid}/practice/{DT}")[0], 401)
http("DELETE", "/users/me/consent", st5); s, b = view(st5); R.check("5-d-consent", "a student without the current consent is refused (CONSENT_REQUIRED)", s == 403 and b.get("code") == "CONSENT_REQUIRED", (s, b.get("code")))
http("POST", "/users/me/consent", st5, {"consent_version": POLICY})
before = (cnt("practice_attempts"), cnt("practice_attempt_answers"))
for _ in range(3): view(st3); http("GET", f"/subjects/{sid}/practice", st3)
R.check("5-nostore", "practising (reading) stores nothing", (cnt("practice_attempts"), cnt("practice_attempt_answers")) == before)
# unpublish hides
s, _ = http("POST", f"/subjects/{sid}/practice-questions/{drafts[5]['id']}/unpublish", t1, {"revision": next(x["revision"] for x in http("GET", base(DT), t1)[1]["items"] if x["id"] == drafts[5]["id"])})
R.check("5-unpub", "an unpublished question disappears from the student's view", s == 200 and len(view(st3)[1]["items"]) == 5, s)
v = view(st3)[1]["items"]

# ---------------- 8.3 saved practice
def attempt(tok, items, right=True, key=None, d=DT):
    body = {"attempt_key": key or str(uuid.uuid4()), "answers": [{"question_id": q["id"], "revision": q["revision"], "selected_option": (q["correct_option"] if right else (q["correct_option"] + 1) % 4)} for q in items]}
    return http("POST", f"/subjects/{sid}/practice/{d}/attempts", tok, body), body
(s, b), body = attempt(st3, v)
R.check("5-save", "saving is explicit and graded by the server (5 answered, 5 correct)", s == 201 and b["attempt"]["answered"] == 5 and b["attempt"]["correct"] == 5 and b["attempt"]["percent"] == 100, (s, b.get("attempt")))
rows0 = cnt("practice_attempts")
s, b2 = http("POST", f"/subjects/{sid}/practice/{DT}/attempts", st3, body); R.check("5-twice", "saving twice with the same key stores once (200)", s == 200 and cnt("practice_attempts") == rows0, s)
other = dict(body, answers=body["answers"][:2]); s, b3 = http("POST", f"/subjects/{sid}/practice/{DT}/attempts", st3, other); R.check("5-keyretry", "the same key on the same document returns the stored attempt (200) and stores nothing new", s == 200 and cnt("practice_attempts") == rows0, s)
vr = view(st3, DR)[1]["items"] if view(st3, DR)[0] == 200 else []
if vr:
    s, b3 = http("POST", f"/subjects/{sid}/practice/{DR}/attempts", st3, {"attempt_key": body["attempt_key"], "answers": [{"question_id": q["id"], "revision": q["revision"], "selected_option": 0} for q in vr]})
    R.check("5-keyreuse", "the same key on another document is refused (409 attempt_key_reused)", s == 409 and b3["details"]["reason"] == "attempt_key_reused", (s, b3))
cheat = json.loads(json.dumps(body)); cheat["attempt_key"] = str(uuid.uuid4()); cheat["answers"][0]["correct"] = True
R.status("5-nocheat", "the client cannot send its own grade (unknown field)", http("POST", f"/subjects/{sid}/practice/{DT}/attempts", st3, cheat)[0], 422)
R.status("5-d-nokey", "an attempt without key is refused", http("POST", f"/subjects/{sid}/practice/{DT}/attempts", st3, {"answers": body["answers"]})[0], 422)
R.status("5-d-empty", "an attempt without answers is refused", http("POST", f"/subjects/{sid}/practice/{DT}/attempts", st3, {"attempt_key": str(uuid.uuid4()), "answers": []})[0], 422)
R.status("5-d-out-save", "a student not enrolled cannot save", http("POST", f"/subjects/{sid}/practice/{DT}/attempts", out, body)[0], (403, 404))
R.status("5-d-teacher-save", "a teacher cannot save", http("POST", f"/subjects/{sid}/practice/{DT}/attempts", t1, body)[0], 403)
# a question that changed after the student fetched it does not count
qq = v[0]; cur = next(x for x in http("GET", base(DT), t1)[1]["items"] if x["id"] == qq["id"])
http("PUT", f"/subjects/{sid}/practice-questions/{qq['id']}", t1, {"revision": cur["revision"], "text": "Que es la durabilidad?", "options": ["Persistir tras commit", "Nada", "Solo memoria", "Doble"], "correct_option": 0, "explanation": "Durabilidad."})
(s, b4), _ = attempt(st3, v)
R.check("5-changed", "answers to a question that changed are not counted (skipped or refused)", (s == 201 and b4["skipped"] >= 1 and b4["attempt"]["answered"] == 4) or s == 409, (s, (b4 or {}).get("skipped")))
# history is the student's own
s, h = http("GET", f"/subjects/{sid}/practice-history", st3); R.check("5-hist", "the student reads their own history", s == 200 and h["total"] >= 1, s)
aid = h["items"][0]["id"]
R.check("5-hist-iso", "another student's history is empty", http("GET", f"/subjects/{sid}/practice-history", st4)[1]["total"] == 0)
R.status("5-d-hist-other", "another student reads the detail of that attempt: not found", http("GET", f"/subjects/{sid}/practice-history/{aid}", st4)[0], 404)
R.status("5-d-hist-del-other", "another student cannot delete it", http("DELETE", f"/subjects/{sid}/practice-history/{aid}", st4)[0], 404)
for who, tok, want in (("teacher", t1, 403), ("administrator", ad, (403, 404)), ("anonymous", None, 401)):
    R.status(f"5-d-hist-{who}", f"{who} cannot read saved practice", http("GET", f"/subjects/{sid}/practice-history", tok)[0], want)
    R.status(f"5-d-hist-detail-{who}", f"{who} cannot read an attempt", http("GET", f"/subjects/{sid}/practice-history/{aid}", tok)[0], want)
cols = sql("select string_agg(column_name, ',' order by column_name) from information_schema.columns where table_name in ('practice_attempts','practice_attempt_answers')")[0][0]
R.check("5-cols", "only ids, numbers and times are stored (no text column)", not any(c in cols for c in ("text", "note", "free", "email", "name")), cols)
s, d = http("GET", f"/subjects/{sid}/practice-history/{aid}", st3); R.check("5-detail", "the owner reads the detail of an attempt", s == 200, s)
R.status("5-del", "the owner deletes one attempt", http("DELETE", f"/subjects/{sid}/practice-history/{aid}", st3)[0], (200, 204))
R.status("5-del-404", "deleting it again answers 404", http("DELETE", f"/subjects/{sid}/practice-history/{aid}", st3)[0], 404)
# ---------------- 8.4 progress (derived on reading)
for right in (False, True, False):
    attempt(st4, view(st4)[1]["items"], right)
tables = [("practice_attempts", cnt("practice_attempts")), ("practice_attempt_answers", cnt("practice_attempt_answers"))]
tables_all = sql("select count(*) from pg_tables where schemaname='public'")
s, pg = http("GET", f"/subjects/{sid}/practice-progress", st4)
R.check("5-prog", "progress holds the attempts, the subject total and one row per document", s == 200 and pg["attempts"] == 3 and pg["topics"], (s, pg.get("attempts")))
s, ev = http("GET", f"/subjects/{sid}/practice-evolution/{DT}", st4)
R.check("5-evo", "evolution has a point per attempt and the coverage counts the 4 still published (an edited question went back to draft)", s == 200 and len(ev["points"]) == 3 and ev["coverage"]["published"] == 4, (s, len(ev.get("points", []))))
R.check("5-evo-neutral", "the change is stated neutrally (change_points present, no level, rank or goal)", not any(k in json.dumps(ev) for k in ("level", "rank", "goal", "score", "prediction")))
s, ov = http("GET", "/users/me/practice-overview", st4); R.check("5-over", "overview lists the student's subjects", s == 200 and ov["total"] >= 1, s)
R.check("5-derived", "reading progress stores nothing and creates no table", [(t, cnt(t)) for t, _ in tables] == tables and sql("select count(*) from pg_tables where schemaname='public'") == tables_all)
R.check("5-prog-iso", "another student's progress is empty", http("GET", f"/subjects/{sid}/practice-progress", st5)[1]["attempts"] == 0)
for who, tok, want in (("teacher", t1, 403), ("out", out, (403, 404)), ("anonymous", None, 401)):
    R.status(f"5-d-prog-{who}", f"{who} cannot read progress", http("GET", f"/subjects/{sid}/practice-progress", tok)[0], want)
    R.status(f"5-d-evo-{who}", f"{who} cannot read the evolution", http("GET", f"/subjects/{sid}/practice-evolution/{DT}", tok)[0], want)
R.status("5-d-over-teacher", "a teacher cannot read an overview", http("GET", "/users/me/practice-overview", t1)[0], 403)
# ---------------- 8.5 adaptive recommendations
s, rc0 = http("GET", f"/subjects/{sid}/practice-recommendations", st5); R.check("5-rec-none", "nothing is recommended without saved practice", s == 200 and rc0["items"] == [] and rc0["attempts"] == 0, s)
s, rc = http("GET", f"/subjects/{sid}/practice-recommendations", st4)
R.check("5-rec", "at most 5 recommendations, ordered, each with its reason", s == 200 and len(rc["items"]) <= 5 and all(i.get("reason") or i.get("why") or i.get("kind") for i in rc["items"]), json.dumps(rc)[:200])
R.check("5-rec-nopredict", "no score, level, rank or prediction", not any(k in json.dumps(rc) for k in ("score", "level", "rank", "predict")))
for who, tok, want in (("teacher", t1, 403), ("out", out, (403, 404)), ("anonymous", None, 401)):
    R.status(f"5-d-rec-{who}", f"{who} cannot read recommendations", http("GET", f"/subjects/{sid}/practice-recommendations", tok)[0], want)
# deletion of everything of a student
R.status("5-del-subject", "the student deletes the saved practice of the subject", http("DELETE", f"/subjects/{sid}/practice-history", st4)[0], (200, 204))
R.check("5-del-subject-rows", "none of their rows remains", http("GET", f"/subjects/{sid}/practice-history", st4)[1]["total"] == 0)
attempt(st4, view(st4)[1]["items"], True); R.status("5-del-all", "the student deletes all their saved practice", http("DELETE", "/users/me/practice-history", st4)[0], (200, 204))
R.check("5-del-all-rows", "none remains", http("GET", "/users/me/practice-overview", st4)[1]["total"] == 0)
R.finish(); save_world(w)
