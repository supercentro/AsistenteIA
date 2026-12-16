"""Worst-case measurement of D9 (change `student-learning-progress`), disposable database only.

One student, 20 subjects x 10 documents x 100 questions, 50 attempts of 100 answers per document:
1 000 000 stored answers for that single student. Proves the seed, then times the two readings.
"""

import statistics
import sys
import time
import uuid

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.practice_attempt_repository import PracticeAttemptRepository
from app.services.practice_progress_service import PracticeProgressService
from tests.sql_support import insert_document, insert_enrollment, insert_subject, insert_user

URL = sys.argv[1]

from alembic import command
from tests.db_support import alembic_config

command.upgrade(alembic_config(URL), 'head')
SUBJECTS, DOCS = 20, 10

engine = create_engine(URL)
if len(sys.argv) > 2:  # reuse the seeded database: only the measurement is repeated
    with engine.begin() as c:
        student = c.execute(text("SELECT id FROM users WHERE email = 'perf.student@example.com'")).scalar_one()
        first_document = c.execute(text("SELECT min(id::text)::uuid FROM documents")).scalar_one()
        first_subject = c.execute(text("SELECT subject_id FROM documents WHERE id = :d"), {"d": first_document}).scalar_one()
        for table in ("practice_attempts", "practice_attempt_answers", "practice_questions"):
            print("seed", table, c.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())
else:
    teacher = insert_user(URL, "perf.teacher@example.com", "teacher")
    student = insert_user(URL, "perf.student@example.com", "student")
    first_subject = first_document = None
    for s in range(SUBJECTS):
        subject = insert_subject(URL, teacher, f"Perf subject {s}")
        insert_enrollment(URL, subject, student)
        for d in range(DOCS):
            document = insert_document(URL, subject, f"doc{d}.pdf", "ready")
            if first_subject is None:
                first_subject, first_document = subject, document

    with engine.begin() as c:
        c.execute(text(
            "INSERT INTO practice_questions (id, subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision) "
            "SELECT gen_random_uuid(), d.subject_id, d.id, 'published', 'Q', '{a,b,c,d}', 0, 'x', 1 "
            "FROM documents d, generate_series(1, 100)"))
        c.execute(text(
            "INSERT INTO practice_attempts (id, student_id, subject_id, document_id, attempt_key, "
            "policy_version, created_at) "
            "SELECT gen_random_uuid(), :s, d.subject_id, d.id, gen_random_uuid(), 'x', "
            "now() - (g || ' minutes')::interval FROM documents d, generate_series(1, 50) g"),
            {"s": student})
        c.execute(text(
            "INSERT INTO practice_attempt_answers (attempt_id, position, question_id, "
            "question_revision, selected_option, is_correct) "
            "SELECT a.id, q.rn, q.id, 1, 0, (random() < 0.6) FROM practice_attempts a "
            "JOIN (SELECT id, document_id, row_number() OVER (PARTITION BY document_id ORDER BY id) - 1 "
            "AS rn FROM practice_questions) q ON q.document_id = a.document_id"))
        c.execute(text("ANALYZE"))
        for table in ("practice_attempts", "practice_attempt_answers", "practice_questions"):
            print("seed", table, c.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())


with Session(engine) as session:
    user = session.get(User, student)
    assert user is not None
    service = PracticeProgressService(PracticeAttemptRepository(session))

    def timed(label, call, runs=7):
        samples = []
        for _ in range(runs):
            start = time.perf_counter()
            result = call()
            samples.append((time.perf_counter() - start) * 1000)
        print(f"{label}: median {statistics.median(samples):.0f} ms, max {max(samples):.0f} ms")
        return result

    evo = timed("evolution of one document (50 attempts x 100 answers)",
                lambda: service.evolution(user, first_subject, first_document))
    print("  points", len(evo.points), "coverage", evo.coverage)
    ov = timed("overview page of 20 subjects (1 000 000 answers behind it)",
               lambda: service.overview(user, limit=20, offset=0))
    print("  items", len(ov.items), "total", ov.total, "answered of first", ov.items[0].answered)
    ov1 = timed("overview page of 1 subject", lambda: service.overview(user, limit=1, offset=0))
    print("  items", len(ov1.items))
