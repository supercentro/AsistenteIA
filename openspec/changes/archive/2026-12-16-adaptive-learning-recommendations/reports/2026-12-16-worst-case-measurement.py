"""Worst-case measurement of D12 (change `adaptive-learning-recommendations`), disposable DB only.

One student with 20 subjects x 10 documents x 100 published questions and 50 attempts of 100
answers per document (1 000 000 stored answers), plus one heavy subject of 50 documents of which 40
are practised (200 000 more answers). Proves the seed, then times the recommendation of a normal
and of the heavy subject. Prints the statement count of one read.
"""

import statistics
import sys
import time

from alembic import command
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.practice_attempt_repository import PracticeAttemptRepository
from app.services.practice_recommendation_service import PracticeRecommendationService
from tests.db_support import alembic_config
from tests.sql_support import insert_document, insert_enrollment, insert_subject, insert_user

URL = sys.argv[1]
command.upgrade(alembic_config(URL), "head")
SUBJECTS, DOCS, HEAVY_DOCS, HEAVY_PRACTISED = 20, 10, 50, 40
engine = create_engine(URL)


def counts(c) -> dict[str, int]:
    return {
        t: c.execute(text(f"SELECT count(*) FROM {t}")).scalar_one()
        for t in ("practice_attempts", "practice_attempt_answers", "practice_questions")
    }


teacher = insert_user(URL, "perf.teacher@example.com", "teacher")
student = insert_user(URL, "perf.student@example.com", "student")
normal_subject = heavy_subject = None
for s in range(SUBJECTS + 1):
    subject = insert_subject(URL, teacher, f"Perf subject {s}")
    insert_enrollment(URL, subject, student)
    heavy = s == SUBJECTS
    for d in range(HEAVY_DOCS if heavy else DOCS):
        insert_document(URL, subject, f"doc{d:02d}.pdf", "ready")
    normal_subject = normal_subject or subject
    heavy_subject = subject if heavy else heavy_subject

with engine.begin() as c:
    c.execute(
        text(
            "INSERT INTO practice_questions (id, subject_id, document_id, state, text, options, "
            "correct_option, explanation, revision, topic_title, topic_start_page, topic_end_page) "
            "SELECT gen_random_uuid(), d.subject_id, d.id, 'published', 'Q', '{a,b,c,d}', 0, 'x', 1, "
            "'Topic ' || (g % 5), 1, 2 FROM documents d, generate_series(1, 100) g"
        )
    )
    c.execute(
        text(
            "INSERT INTO practice_attempts (id, student_id, subject_id, document_id, attempt_key, "
            "policy_version, created_at) "
            "SELECT gen_random_uuid(), :s, d.subject_id, d.id, gen_random_uuid(), 'x', "
            "now() - (g || ' minutes')::interval FROM documents d, generate_series(1, 50) g"
        ),
        {"s": student},
    )
    c.execute(
        text(
            "INSERT INTO practice_attempt_answers (attempt_id, position, question_id, "
            "question_revision, selected_option, is_correct, topic_title, topic_start_page, "
            "topic_end_page) "
            "SELECT a.id, q.rn, q.id, 1, 0, (random() < 0.6), q.topic_title, 1, 2 FROM practice_attempts a "
            "JOIN (SELECT id, document_id, topic_title, row_number() OVER (PARTITION BY document_id "
            "ORDER BY id) - 1 AS rn FROM practice_questions) q ON q.document_id = a.document_id"
        )
    )
    # Ten documents of the heavy subject are never practised; a tenth of the questions was edited.
    c.execute(
        text(
            "DELETE FROM practice_attempts WHERE subject_id = :s AND document_id IN "
            "(SELECT id FROM documents WHERE subject_id = :s ORDER BY filename DESC LIMIT :n)"
        ),
        {"s": heavy_subject, "n": HEAVY_DOCS - HEAVY_PRACTISED},
    )
    c.execute(text("UPDATE practice_questions SET revision = 2 WHERE random() < 0.1"))
    c.execute(text("ANALYZE"))
    seeded = counts(c)
    print("seed", seeded)
    heavy_answers = c.execute(
        text(
            "SELECT count(*) FROM practice_attempt_answers a JOIN practice_attempts t "
            "ON t.id = a.attempt_id WHERE t.subject_id = :s"
        ),
        {"s": heavy_subject},
    ).scalar_one()
    print("answers behind the heavy subject", heavy_answers)
    assert seeded["practice_attempt_answers"] > 1_000_000
    assert heavy_answers >= (HEAVY_PRACTISED * 50 * 100) - 1


class Statements:
    def __init__(self) -> None:
        self.count = 0

    def __enter__(self):
        event.listen(Engine, "before_cursor_execute", self._on)
        return self

    def __exit__(self, *_):
        event.remove(Engine, "before_cursor_execute", self._on)

    def _on(self, *_):
        self.count += 1


with Session(engine) as session:
    user = session.get(User, student)
    assert user is not None
    service = PracticeRecommendationService(PracticeAttemptRepository(session))

    def timed(label, subject, runs=7):
        samples = []
        result = None
        for _ in range(runs):
            start = time.perf_counter()
            result = service.read(user, subject)
            samples.append((time.perf_counter() - start) * 1000)
            session.rollback()
        print(f"{label}: median {statistics.median(samples):.0f} ms, max {max(samples):.0f} ms")
        return result

    for label, subject in (
        ("subject of 10 documents (1 000 000 answers behind it)", normal_subject),
        ("heavy subject of 50 documents, 40 practised", heavy_subject),
    ):
        with Statements() as statements:
            result = timed(label, subject)
        print(
            "  attempts", result.attempts, "total", result.total, "shown", len(result.items),
            "kinds", [i.kind for i in result.items], "statements per read", statements.count // 7,
        )
