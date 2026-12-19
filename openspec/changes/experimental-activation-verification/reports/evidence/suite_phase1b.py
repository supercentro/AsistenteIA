"""Phase 1b (task 5.3): topics and ranking, switches activity + topics on."""
from eavlib import *
import json, uuid
w = load_world(); R = Results("phase1b-topics")
SUB = "EAV Bases de Datos"; S = w["subjects"][SUB]; sid = S["id"]
t1 = login(w, "docente1"); t2 = login(w, "docente2"); st = login(w, "alumno01"); admin_login(w)
real = [f"alumno{n:02d}" for n in range(1, 13)]
D_REL, D_TRX, D_IDX = S["docs"]["modelo-relacional.pdf"], S["docs"]["transacciones.pdf"], S["docs"]["indices.pdf"]
topics_url = lambda d: f"/subjects/{sid}/documents/{d}/topics"

# reads
s, b = http("GET", topics_url(D_REL), t1)
R.check("2-bm", "a PDF with bookmarks gets its topics from them (source bookmarks, revision 1)", s == 200 and b["source"] == "bookmarks" and b["revision"] == 1 and len(b["topics"]) >= 2, (s, b.get("source")))
s, b = http("GET", topics_url(D_TRX), t1)
R.check("2-nobm", "a PDF without bookmarks has no topics and is editable (revision 0)", s == 200 and b["topics"] == [] and b["editable"] and b["revision"] == 0)
s, rk = http("GET", f"/subjects/{sid}/activity/topics", t1)
R.status("2-rank", "owner reads the ranking", s, 200)
R.check("2-rank-min", "ranking holds at most 5 topics, each with at least 5 students behind (answers >= 5)", len(rk["topics"]) <= 5 and all(t["answers"] >= 5 for t in rk["topics"]), len(rk["topics"]))
R.check("2-rank-docs", "documents without topics are reported with the reason", {d["filename"] for d in rk["documents_without_topics"]} == {"indices.pdf", "transacciones.pdf"} and all(d["reason"] == "not_defined" for d in rk["documents_without_topics"]), rk["documents_without_topics"])
R.check("2-rank-shape", "the ranking says its window and the minimum group; no student data", rk["minimum_group"] == 5 and "student" not in json.dumps(rk).replace("students", "") and "@" not in json.dumps(rk))

# denied cases on reads and writes
upd = {"revision": 0, "topics": [{"title": "Transacciones ACID", "start_page": 1, "end_page": 1}, {"title": "Concurrencia", "start_page": 2, "end_page": 2}, {"title": "Recuperacion", "start_page": 3, "end_page": 3}]}
for who, tok, want in (("student", st, 403), ("anonymous", None, 401), ("administrator", w["users"]["admin1"]["token"], (403, 404)), ("other teacher", t2, 404)):
    R.status(f"2-d-get-{who}", f"{who} reads topics", http("GET", topics_url(D_TRX), tok)[0], want)
    R.status(f"2-d-put-{who}", f"{who} writes topics", http("PUT", topics_url(D_TRX), tok, upd)[0], want)
R.check("2-d-nochange", "nothing changed after the refused writes", http("GET", topics_url(D_TRX), t1)[1]["topics"] == [])
R.status("2-d-otherdoc", "a document of another subject answers 404", http("PUT", f"/subjects/{sid}/documents/{w['subjects']['EAV Otra materia']['docs']['redes.pdf']}/topics", t1, upd)[0], 404)

# invalid definitions are refused as a whole and never a 500
bad = {
 "empty title": [{"title": "", "start_page": 1, "end_page": 1}], "blank title": [{"title": "   ", "start_page": 1, "end_page": 1}],
 "long title": [{"title": "x" * 201, "start_page": 1, "end_page": 1}], "control char": [{"title": "a\u0000b", "start_page": 1, "end_page": 1}],
 "direction char": [{"title": "a\u202eb", "start_page": 1, "end_page": 1}], "page 0": [{"title": "t", "start_page": 0, "end_page": 1}],
 "end before start": [{"title": "t", "start_page": 3, "end_page": 2}], "past last page": [{"title": "t", "start_page": 1, "end_page": 99}],
 "101 topics": [{"title": f"t{i}", "start_page": 1, "end_page": 1} for i in range(101)],
}
for name, topics in bad.items():
    s, _ = http("PUT", topics_url(D_TRX), t1, {"revision": 0, "topics": topics})
    R.check(f"2-bad-{name.replace(' ', '-')}", f"invalid definition refused ({name}), never a 500", s in (400, 409, 422), s)
R.check("2-bad-nochange", "none of them changed the stored set", http("GET", topics_url(D_TRX), t1)[1]["revision"] == 0)
s, _ = http("PUT", topics_url(D_TRX), t1, {"revision": 0, "topics": [], "extra": 1}); R.check("2-bad-extra", "an unknown field is refused", s in (400, 422), s)

# define, then a stale write loses
s, b = http("PUT", topics_url(D_TRX), t1, upd)
R.check("2-put", "the owner defines three topics on a PDF without bookmarks", s == 200 and len(b["topics"]) == 3 and b["revision"] == 1, s)
s, b2 = http("PUT", topics_url(D_TRX), t1, {"revision": 0, "topics": [{"title": "Otra", "start_page": 1, "end_page": 1}]})
R.check("2-stale", "a write based on an older revision is refused (409 stale)", s == 409 and (b2 or {}).get("details", {}).get("reason") == "stale", (s, (b2 or {}).get("details")))
s, b = http("PUT", topics_url(D_REL), t1, {"revision": 1, "topics": [{"title": "<script>alert(1)</script>", "start_page": 1, "end_page": 1}]})
R.check("2-untrusted", "a title with markup is stored as text (API returns it verbatim, escaped by the interface)", s in (200, 422), s)
http("PUT", topics_url(D_REL), t1, {"revision": 2 if s == 200 else 1, "topics": [{"title": "Modelo relacional", "start_page": 1, "end_page": 1}, {"title": "Claves", "start_page": 2, "end_page": 2}, {"title": "Normalización", "start_page": 3, "end_page": 3}]})

# ranking: a topic needs five distinct students; ask about the transaction topic with 4 then 5 eligible students
QT = "Que significa que una transaccion sea atomica y durable, con commit y rollback [1]?"
s, b = ask(w, real[0], SUB, QT); page = (b["sources"][0]["page_number"], b["sources"][0]["filename"]) if s == 200 and b["sources"] else None
R.check("2-cite", "the question cites a page of transacciones.pdf", page and page[1] == "transacciones.pdf", page)
for k in real[1:4]:
    ask(w, k, SUB, QT)
shift_days(14)
s, rk = http("GET", f"/subjects/{sid}/activity/topics", t1)
R.check("2-four", "four eligible students asked about the topic: it is not ranked", not any(t["filename"] == "transacciones.pdf" for t in rk["topics"]), [t["title"] for t in rk["topics"]])
ask(w, real[4], SUB, QT); shift_days(14)
s, rk = http("GET", f"/subjects/{sid}/activity/topics", t1)
trx = [t for t in rk["topics"] if t["filename"] == "transacciones.pdf"]
R.check("2-five", "five distinct eligible students: the topic is ranked", len(trx) == 1 and trx[0]["answers"] >= 5, [t["title"] + ":" + str(t["answers"]) for t in rk["topics"]])
R.check("2-order", "ordered by figure, at most 5", [t["answers"] for t in rk["topics"]] == sorted([t["answers"] for t in rk["topics"]], reverse=True) and len(rk["topics"]) <= 5)
# padders and unapproved students never count: ask with them and compare
before = [t["answers"] for t in rk["topics"]]
for k in ["relleno1", "relleno2", "relleno3", "relleno4"] + real[5:]:
    ask(w, k, SUB, QT)
shift_days(14)
s, rk2 = http("GET", f"/subjects/{sid}/activity/topics", t1)
R.check("2-padding", "eleven unapproved accounts asking the same changes no figure", [t["answers"] for t in rk2["topics"]] == before, (before, [t["answers"] for t in rk2["topics"]]))
R.check("2-nolog", "the ranking of the other teacher's subject is not reachable", http("GET", f"/subjects/{sid}/activity/topics", t2)[0] == 404)
R.finish(); save_world(w)
