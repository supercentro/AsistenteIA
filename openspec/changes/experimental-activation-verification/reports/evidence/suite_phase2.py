"""Phase 2 (task 6.1): learning signals, switches activity + topics + signals on."""
from eavlib import *
import json, subprocess
w = load_world(); R = Results("phase2-signals")
SUB = "EAV Bases de Datos"; S = w["subjects"][SUB]; sid = S["id"]; IDX = S["docs"]["indices.pdf"]
t1 = login(w, "docente1"); t2 = login(w, "docente2"); st = login(w, "alumno01"); admin_login(w)
real = [f"alumno{n:02d}" for n in range(1, 13)]
sig = lambda: http("GET", f"/subjects/{sid}/activity/signals", t1)
topic = lambda b, title: next((t for t in b["topics"] if t["title"] == title), None)

# setup of the 5/5 case on the transactions topic: five approved students with a signal and five without
operator_students(w, "approve-student", real[5:10])
QP = "Que significa que una transaccion sea atomica y durable, con commit y rollback [1]?"
for k in real[:5]: ask(w, k, SUB, "No entendi " + QP)
for k in real[5:10]: ask(w, k, SUB, QP)
shift_days(14)

# denied cases
for who, tok, want in (("student", st, 403), ("anonymous", None, 401), ("other teacher", t2, 404), ("administrator", w["users"]["admin1"]["token"], (403, 404))):
    R.status(f"3-d-{who}", f"{who} reads the signals", http("GET", f"/subjects/{sid}/activity/signals", tok)[0], want)
R.status("3-d-nosubj", "an unknown subject answers 404", http("GET", f"/subjects/{uuid.uuid4()}/activity/signals", t1)[0], 404)
b = sig()[1]
R.check("3-shape", "catalogue v3-draft, minimum group 5, inheritance gap 30 minutes", b["catalogue_version"] == "v3-draft" and b["minimum_group"] == 5 and b["inheritance_gap_minutes"] == 30)
t = topic(b, "Transacciones ACID")
R.check("3-listed-55", "5 with a signal and 5 without in one topic: listed with aggregates", t and t["students_asked"] == 10 and t["students_with_signal"] == 5, t)

# approve the last two students (12 approved) and define the two topics of indices.pdf
operator_students(w, "approve-student", real[10:]); real = real[:12]
s, _ = http("PUT", f"/subjects/{sid}/documents/{IDX}/topics", t1, {"revision": 0, "topics": [{"title": "Indices B-tree", "start_page": 1, "end_page": 1}, {"title": "Indices hash", "start_page": 2, "end_page": 2}]})
R.status("3-define", "owner defines the two topics of indices.pdf", s, 200)
P1 = "un indice B-tree acelera busquedas por igualdad y por rango [1]?"
P2 = "un indice hash sirve solamente para busquedas por igualdad [1]?"
# --- topic 1: four with a signal and five without: not listed
for k in real[:4]: ask(w, k, SUB, "No entendi " + P1)
for k in real[4:9]: ask(w, k, SUB, "Que es " + P1)
shift_days(14); b = sig()[1]
R.check("3-four", "4 with a signal and 5 without: the topic is not listed", topic(b, "Indices B-tree") is None, [x["title"] for x in b["topics"]])
# --- a denied declaration does not count
ask(w, real[9], SUB, "No estoy perdido, entendi todo: " + P1); shift_days(14); b = sig()[1]
R.check("3-denied", "'no estoy perdido, entendi todo' is not a declaration: still not listed", topic(b, "Indices B-tree") is None)
# --- 'no, estoy perdido' is a declaration (negation in another clause): the fifth student
ask(w, real[9], SUB, "No, estoy perdido: " + P1); shift_days(14); b = sig()[1]
t = topic(b, "Indices B-tree")
R.check("3-five", "5 with a signal and 5 without: the topic is listed (10 asked, 5 with a signal)", t and t["students_asked"] == 10 and t["students_with_signal"] == 5, t)
# --- a polite request to explain again is a declaration (spec scenario 'Polite request'): the sixth student
ask(w, real[10], SUB, "No me lo explicas de nuevo? " + P1); shift_days(14); b = sig()[1]
t = topic(b, "Indices B-tree")
R.check("3-polite", "'no me lo explicas de nuevo?' is a declaration: 11 asked, 6 with a signal", t and t["students_asked"] == 11 and t["students_with_signal"] == 6, t)
# --- almost everyone: eight with a signal and four without
for k in real[:8]: ask(w, k, SUB, "No entendi " + P2)
for k in real[8:]: ask(w, k, SUB, "Que es " + P2)
shift_days(14); b = sig()[1]
R.check("3-almost", "8 with a signal and 4 without: not listed", topic(b, "Indices hash") is None, [x["title"] for x in b["topics"]])
# --- aggregates only
body = json.dumps(b)
R.check("3-noleak", "no student, e-mail, id of an account or question text in the body", not any(x in body for x in ("@", "alumno", "entendi", "student_id")))
R.check("3-fields", "a listed topic carries only its aggregates", all(set(t) == {"topic_id", "title", "document_id", "filename", "start_page", "end_page", "counted_since", "students_asked", "students_with_signal"} for t in b["topics"]), [sorted(t) for t in b["topics"]][:1])
logs = subprocess.run(["docker", "logs", "eav-api-" + run_id().replace("run.", "")], capture_output=True, text=True)
text = logs.stdout + logs.stderr
R.check("3-nolog", "the API log holds no question text, e-mail or password", not any(x in text for x in ("No entendi", "entendi todo", "@eav.example.com", "pw-")), len(text))
# figures never reveal who: the table of messages is read by the teacher's role? the role has no access to messages through the API
s, b = http("GET", "/conversations", t1)
R.check("3-roles", "a teacher cannot list the conversations of students through any route", s == 403 or (s == 200 and "entendi" not in json.dumps(b)), s)
R.finish(); save_world(w)
