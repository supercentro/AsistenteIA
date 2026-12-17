"""Manual case of task 6.1: more than five candidates. Fictitious data, disposable database.

Runs inside a throwaway API container; talks HTTP to the real Uvicorn server on localhost:8000.
"""

import json
import secrets
import urllib.error
import urllib.request
import uuid

from sqlalchemy import create_engine, text

from app.core.config import load_settings

API = "http://127.0.0.1:8000/api/v1"
engine = create_engine(str(load_settings().database_url))


def sql(statement: str, **values: object) -> None:
    with engine.begin() as connection:
        connection.execute(text(statement), values)


def call(method: str, path: str, token: str | None = None, body: object = None) -> tuple[int, dict]:
    request = urllib.request.Request(API + path, method=method)
    request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    data = None if body is None else json.dumps(body).encode()
    try:
        with urllib.request.urlopen(request, data) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


password = secrets.token_urlsafe(18)
for email in ("teacher-cap@example.com", "student-cap@example.com"):
    status, _ = call("POST", "/auth/register", body={"name": "Fictitious", "email": email, "password": password})
    print(f"register {email.split('@')[0]}: {status}")
sql("UPDATE users SET role = 'teacher' WHERE email = 'teacher-cap@example.com'")


def login(email: str) -> str:
    return call("POST", "/auth/login", body={"email": email, "password": password})[1]["access_token"]


teacher, student = login("teacher-cap@example.com"), login("student-cap@example.com")
status, subject = call("POST", "/subjects", teacher, {"name": "Fictitious databases"})
print(f"create subject: {status}")
status, _ = call("POST", f"/subjects/{subject['id']}/enrollments", teacher, {"student_email": "student-cap@example.com"})
print(f"enrol: {status}")

documents = []
for n in range(7):
    document = uuid.uuid4()
    sql(
        "INSERT INTO documents (id, subject_id, filename, content_type, size_bytes, status) "
        "VALUES (:id, :s, :f, 'application/pdf', 10, CAST('ready' AS document_status))",
        id=document, s=subject["id"], f=f"doc-{n}.pdf",
    )
    questions = [uuid.uuid4() for _ in range(3)]
    for index, question in enumerate(questions):
        sql(
            "INSERT INTO practice_questions (id, subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision) VALUES (:id, :s, :d, 'published', :t, "
            "'{a,b,c,d}', 2, 'Because.', 1)",
            id=question, s=subject["id"], d=document, t=f"doc {n} question {index}?",
        )
    documents.append((document, questions))
print("seeded: 7 documents, 3 published questions each")

base = f"/subjects/{subject['id']}"
status, _ = call("POST", "/users/me/consent", student, {"consent_version": "2026-12-v3"})
print(f"consent: {status}")
status, body = call("GET", f"{base}/practice-recommendations", student)
print(f"A. nothing saved, 7 documents with questions: {status} total={body['total']} items={len(body['items'])}")
assert (status, body["total"], body["items"]) == (200, 0, [])

first, questions = documents[0]
status, _ = call(
    "POST", f"{base}/practice/{first}/attempts", student,
    {"attempt_key": str(uuid.uuid4()),
     "answers": [{"question_id": str(q), "revision": 1, "selected_option": 0} for q in questions]},
)
print(f"B. save one practice with 3 wrong answers: {status}")
status, body = call("GET", f"{base}/practice-recommendations", student)
print(f"C. more than five candidates: {status} attempts={body['attempts']} total={body['total']} items={len(body['items'])}")
for item in body["items"]:
    print(f"   {item['kind']:9} {item['filename']}")
assert status == 200 and body["total"] == 7 and len(body["items"]) == 5
print("RESULT: PASS (7 candidates, 5 shown, total 7)")
