"""Stage B, block D/E (tasks 13.11 to 13.14): ONE generation of practice questions with the real provider for the synthetic subject, the
teacher's publication, and one saved practice of a synthetic student with the views that depend on it. Standard library only.
Usage: window_practice.py <fixture.json> <api-base>
Exactly one provider generation is requested (count 5); it stops at the first answer that is not the expected one and prints only
statuses and counts (no question text, address or credential). Exit 2 on a provider error (the caller runs the critical rollback)."""
import json, sys, uuid, urllib.error, urllib.request

fx = json.load(open(sys.argv[1], encoding="utf-8")); api = sys.argv[2].rstrip("/")
sid, did = fx["subject_id"], fx["document_id"]


def call(method, path, token=None, body=None):
    h = {"Content-Type": "application/json"} if body is not None else {}
    if token:
        h["Authorization"] = "Bearer " + token
    r = urllib.request.Request(api + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=120) as x:
            return x.status, json.loads(x.read() or "null")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or "null")
        except ValueError:
            return e.code, None


def step(ok, what, detail=""):
    print(("PASS " if ok else "FAIL ") + what + (f" [{detail}]" if detail and not ok else ""))
    if not ok:
        sys.exit(2 if "generation" in what else 1)


def login(u):
    s, b = call("POST", "/auth/login", body={"email": u["email"], "password": u["password"]})
    step(s == 200, "login", f"status {s}")
    return b["access_token"]


teacher, student = login(fx["users"]["teacher"]), login(fx["users"]["student"])
s, b = call("POST", f"/subjects/{sid}/documents/{did}/practice-questions", teacher, {"count": 5})
step(s == 201 and b and len(b["items"]) >= 1, "generation: one provider call stored draft questions", f"status {s}")
print(f"drafts stored {len(b['items'])}, discarded {b['discarded']}, duplicates {b['duplicates']}")
for q in b["items"]:
    s2, _ = call("POST", f"/subjects/{sid}/practice-questions/{q['id']}/publish", teacher, {"revision": q["revision"]})
    step(s2 == 200, "publish a draft", f"status {s2}")
s, listing = call("GET", f"/subjects/{sid}/practice/{did}", student)
step(s == 200 and len(listing["items"]) == len(b["items"]), "the student reads the published questions", f"status {s}")
answers = [{"question_id": q["id"], "revision": q["revision"], "selected_option": q["correct_option"] if i % 2 == 0 else (q["correct_option"] + 1) % 4} for i, q in enumerate(listing["items"])]
s, saved = call("POST", f"/subjects/{sid}/practice/{did}/attempts", student, {"attempt_key": str(uuid.uuid4()), "answers": answers})
step(s == 201, "the student saves one practice", f"status {s}")
for path, name in ((f"/subjects/{sid}/practice-history", "history"), (f"/subjects/{sid}/practice-progress", "progress of the subject"), ("/users/me/practice-overview", "overview of the subjects"),
                   (f"/subjects/{sid}/practice-recommendations", "adaptive recommendations"), (f"/subjects/{sid}/practice-evolution/{did}", "evolution of the document")):
    s, body = call("GET", path, student)
    step(s == 200, f"{name} answers 200 with the saved practice", f"status {s}")
print("DONE")
