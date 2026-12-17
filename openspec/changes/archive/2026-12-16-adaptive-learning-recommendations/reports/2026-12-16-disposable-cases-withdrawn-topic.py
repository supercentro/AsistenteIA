
print("--- reproduction of the focused-review finding: a withdrawn topic beside a live one")
status, other = call("POST", "/subjects", teacher, {"name": "Fictitious networks"})
call("POST", f"/subjects/{other['id']}/enrollments", teacher, {"student_email": "student-cap@example.com"})
pdf = uuid.uuid4()
sql(
    "INSERT INTO documents (id, subject_id, filename, content_type, size_bytes, status) "
    "VALUES (:id, :s, 'mixed.pdf', 'application/pdf', 10, CAST('ready' AS document_status))",
    id=pdf, s=other["id"],
)
topics = {}
for title in ("Keys", "Joins"):
    topics[title] = [uuid.uuid4() for _ in range(3)]
    for index, question in enumerate(topics[title]):
        sql(
            "INSERT INTO practice_questions (id, subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision, topic_title, topic_start_page, topic_end_page) "
            "VALUES (:id, :s, :d, 'published', :t, '{a,b,c,d}', 2, 'Because.', 1, :title, 1, 9)",
            id=question, s=other["id"], d=pdf, t=f"{title} {index}?", title=title,
        )
root = f"/subjects/{other['id']}"


def save(answers: list[tuple[uuid.UUID, int]]) -> int:
    return call(
        "POST", f"{root}/practice/{pdf}/attempts", student,
        {"attempt_key": str(uuid.uuid4()),
         "answers": [{"question_id": str(q), "revision": 1, "selected_option": o} for q, o in answers]},
    )[0]


def show(label: str) -> list[tuple[str, str | None]]:
    body = call("GET", f"{root}/practice-recommendations", student)[1]
    found = [(i["kind"], i["title"] or i["filename"]) for i in body["items"]]
    print(f"{label}: {found}")
    return found


print(f"save Keys 3 wrong: {save([(q, 0) for q in topics['Keys']])}")
show("D. before withdrawing")
for question in topics["Keys"]:
    sql("UPDATE practice_questions SET state = 'draft' WHERE id = :id", id=question)
print("teacher side: the 3 Keys questions are now draft; Joins stays published")
show("E. after withdrawing Keys")
print(f"save every published question right: {save([(q, 2) for q in topics['Joins']])}")
after = show("F. after answering everything available right")
print(f"RESULT: withdrawn topic still recommended = {('reinforce', 'Keys') in after}")
