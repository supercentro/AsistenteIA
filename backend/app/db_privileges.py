"""The declarative database privilege matrix (change `database-least-privilege`, task 2.3).

One place states which logical role may do what on which table and column. It is data only: the
grants command (task 4.4) renders it as SQL, the verifier (task 4.5) compares it with the live
catalog, and the tests of `tests/unit/test_db_privileges_*.py` prove that it equals what the
application code needs (derived mechanically by `tests/privilege_inventory.py`).

Rules of the matrix:

* A role has a decision for every table of the model, even if empty (a new table fails a test).
* `KNOWN_COLUMNS` is the snapshot of columns the matrix was reviewed against: a new or removed
  column fails a test until somebody decides who may use it.
* The migrator owns every object and is not listed; `alembic_version` is owned by the migrator
  and has no runtime access, so it is not a model table.
* `select`/`insert`/`update` are column sets. A set equal to every column of the table may be
  rendered as a table-level grant, because a new column fails the test above first.
"""

from dataclasses import dataclass, field
from typing import Final

APP: Final = "app"
WORKER: Final = "worker"
CLI: Final = "cli"
RUNTIME_ROLES: Final = (APP, WORKER, CLI)

KNOWN_COLUMNS: Final[dict[str, frozenset[str]]] = {
    "users": frozenset(
        {
            "id",
            "name",
            "email",
            "password_hash",
            "role",
            "consent_version",
            "consent_accepted_at",
            "consent_withdrawn_at",
            "consent_withdrawn_version",
            "token_version",
            "disabled_at",
            "mfa_generation",
            "mfa_last_step",
            "mfa_failed_count",
            "mfa_locked_until",
            "created_at",
        }
    ),
    "subjects": frozenset(
        {"id", "name", "description", "teacher_id", "created_at", "last_unenrolment_at"}
    ),
    "enrollments": frozenset({"id", "subject_id", "student_id", "created_at"}),
    "documents": frozenset(
        {
            "id",
            "subject_id",
            "filename",
            "content_type",
            "size_bytes",
            "status",
            "error_message",
            "error_code",
            "chunks_count",
            "created_at",
        }
    ),
    "document_chunks": frozenset(
        {
            "id",
            "document_id",
            "subject_id",
            "chunk_index",
            "page_number",
            "content",
            "embedding",
            "created_at",
        }
    ),
    "document_topic_sets": frozenset(
        {"document_id", "subject_id", "source", "revision", "ranges_changed_at"}
    ),
    "document_topics": frozenset(
        {"id", "document_id", "position", "title", "start_page", "end_page"}
    ),
    "ingestion_jobs": frozenset(
        {
            "id",
            "document_id",
            "payload",
            "attempts",
            "locked_by",
            "locked_until",
            "available_at",
            "created_at",
            "updated_at",
        }
    ),
    "conversations": frozenset({"id", "student_id", "subject_id", "created_at"}),
    "messages": frozenset({"id", "conversation_id", "role", "content", "created_at"}),
    "student_subject_preferences": frozenset(
        {
            "id",
            "student_id",
            "subject_id",
            "answer_length",
            "explanation_style",
            "created_at",
            "updated_at",
        }
    ),
    "practice_questions": frozenset(
        {
            "id",
            "subject_id",
            "document_id",
            "state",
            "text",
            "options",
            "correct_option",
            "explanation",
            "revision",
            "topic_title",
            "topic_start_page",
            "topic_end_page",
            "created_at",
            "updated_at",
        }
    ),
    "practice_question_sources": frozenset({"question_id", "chunk_id", "page_number"}),
    "practice_attempts": frozenset(
        {
            "id",
            "student_id",
            "subject_id",
            "document_id",
            "attempt_key",
            "policy_version",
            "created_at",
        }
    ),
    "practice_attempt_answers": frozenset(
        {
            "attempt_id",
            "position",
            "question_id",
            "question_revision",
            "selected_option",
            "is_correct",
            "topic_title",
            "topic_start_page",
            "topic_end_page",
        }
    ),
    "student_metrics_eligibility": frozenset({"student_id", "approved_at"}),
    "llm_usage_events": frozenset(
        {
            "id",
            "occurred_at",
            "model",
            "backend",
            "outcome",
            "http_status",
            "attempts",
            "latency_ms",
            "input_tokens",
            "output_tokens",
            "reasoning_tokens",
            "cached_tokens",
            "purpose",
        }
    ),
    "operator_audit_events": frozenset(
        {
            "id",
            "occurred_at",
            "db_role",
            "operation",
            "account_id",
            "account_role",
            "changed_columns",
            "row_count",
        }
    ),
    "message_sources": frozenset(
        {"id", "message_id", "chunk_id", "document_filename", "page_number", "rank", "score"}
    ),
}


@dataclass(frozen=True)
class TableGrant:
    """What one role may do on one table. Empty means the table is closed to the role."""

    select: frozenset[str] = frozenset()
    insert: frozenset[str] = frozenset()
    update: frozenset[str] = frozenset()
    delete: bool = False
    # A column granted UPDATE only so that SELECT ... FOR UPDATE works (task 2.5 may remove it).
    lock_carrier: str | None = None
    notes: tuple[str, ...] = field(default=(), compare=False)


def _all(table: str) -> frozenset[str]:
    return KNOWN_COLUMNS[table]


def _cols(*names: str) -> frozenset[str]:
    return frozenset(names)


MATRIX: Final[dict[str, dict[str, TableGrant]]] = {
    APP: {
        "users": TableGrant(
            select=_all("users"),
            # `role` is NOT granted (decision DD-9, option A): registration omits it and the server
            # default `student` of migration 0006 supplies it. The consent columns are fetched
            # server values, so the ORM does not insert them either; the consent endpoint UPDATEs.
            insert=_cols("name", "email", "password_hash"),
            update=_cols(
                "consent_version",
                "consent_accepted_at",
                "consent_withdrawn_at",
                "consent_withdrawn_version",
                # Change `admin-security`: the logout moves the version, nothing else of the row.
                "token_version",
                # PR-2: replay and brute-force state of the second factor, never the generation.
                "mfa_last_step",
                "mfa_failed_count",
                "mfa_locked_until",
            ),
            # E3 (change `personal-data-erasure`): the only way a user is deleted is
            # `UserRepository.delete_by_id`, by primary key, with the id of the token (guard test:
            # tests/unit/test_user_delete_guard.py). The foreign keys remove the dependants
            # (enrolments, conversations, messages, sources) without further grants and refuse a
            # teacher who still owns a subject.
            delete=True,
        ),
        "subjects": TableGrant(
            select=_all("subjects"),
            insert=_cols("name", "description", "teacher_id"),
            update=_cols("description", "last_unenrolment_at"),
            delete=True,
            lock_carrier="description",
        ),
        "enrollments": TableGrant(
            select=_all("enrollments"),
            insert=_cols("subject_id", "student_id"),
            delete=True,
        ),
        "documents": TableGrant(
            select=_all("documents"),
            # error_message and error_code are fetched server values: the ORM does not insert them.
            insert=_cols("subject_id", "filename", "content_type", "size_bytes", "status"),
            delete=True,
        ),
        "document_chunks": TableGrant(
            select=_cols(
                "id",
                "document_id",
                "subject_id",
                "chunk_index",
                "page_number",
                "content",
                "embedding",
            ),  # fmt: skip
            notes=("read by the retrieval query that the chat endpoint will use",),
        ),
        "document_topic_sets": TableGrant(
            select=_all("document_topic_sets"),
            insert=_cols("document_id", "subject_id", "source", "revision"),
            # No DELETE: the marker must outlive an emptied set; the row goes with its document.
            update=_cols("source", "revision", "ranges_changed_at"),
        ),
        "document_topics": TableGrant(
            select=_all("document_topics"),
            insert=_cols("document_id", "position", "title", "start_page", "end_page"),
            delete=True,
        ),
        "ingestion_jobs": TableGrant(
            # Not `locked_by` (the fencing token), `locked_until` or `document_id`; nor the columns
            # the INSERT used to return, since the mapper no longer fetches defaults (DD-14).
            select=_cols("id", "payload"),
            # locked_by and locked_until are fetched server values: the ORM does not insert them.
            insert=_cols("document_id", "payload"),
        ),
        "conversations": TableGrant(
            select=_all("conversations"),
            insert=_cols("student_id", "subject_id"),
            delete=True,
        ),
        "messages": TableGrant(
            select=_all("messages"),
            insert=_cols("conversation_id", "role", "content"),
        ),
        "message_sources": TableGrant(
            select=_all("message_sources"),
            insert=_cols(
                "message_id", "chunk_id", "document_filename", "page_number", "rank", "score"
            ),
        ),
        # Change `student-learning-profile`: the choices of a student for a subject. `id` and
        # `created_at` are server values, `updated_at` is set again on each replacement. DELETE:
        # the student's two routes and the removal of an enrolment (every statement carries the
        # student, guard test: tests/unit/test_preference_delete_guard.py).
        "student_subject_preferences": TableGrant(
            # `created_at` is only ever written by its server default and never read.
            select=_cols(
                "id",
                "student_id",
                "subject_id",
                "answer_length",
                "explanation_style",
                "updated_at",
            ),
            insert=_cols("student_id", "subject_id", "answer_length", "explanation_style"),
            update=_cols("answer_length", "explanation_style", "updated_at"),
            delete=True,
        ),
        "practice_questions": TableGrant(
            select=_all("practice_questions"),
            insert=_cols(
                "subject_id",
                "document_id",
                "state",
                "text",
                "options",
                "correct_option",
                "explanation",
                "revision",
                "topic_title",
                "topic_start_page",
                "topic_end_page",
            ),
            update=_cols(
                "state",
                "text",
                "options",
                "correct_option",
                "explanation",
                "revision",
                "updated_at",
            ),
            delete=True,
        ),
        "practice_question_sources": TableGrant(
            select=_all("practice_question_sources"),
            insert=_all("practice_question_sources"),
        ),
        # Change `practice-assessment`: no role updates a saved attempt.
        "practice_attempts": TableGrant(
            # `policy_version` is written as evidence and never read by the application.
            select=_all("practice_attempts") - _cols("policy_version"),
            insert=_cols(
                "student_id", "subject_id", "document_id", "attempt_key", "policy_version"
            ),
            delete=True,
        ),
        "practice_attempt_answers": TableGrant(
            select=_all("practice_attempt_answers"),
            insert=_all("practice_attempt_answers"),
        ),
        # Change `llm-usage-metering` (M6): the application writes one row per model call. Change
        # `llm-usage-dashboard` (B4): it also reads the figures, without `id`, to serve aggregates
        # to an `admin`. It cannot update or delete; purging belongs to the command-line role.
        "llm_usage_events": TableGrant(
            select=_all("llm_usage_events") - _cols("id"),
            insert=_all("llm_usage_events"),
        ),
        # Change `activity-student-eligibility`: read by the aggregates of a teacher; written by the
        # operator commands only (the foreign key removes a row with its account without a grant).
        "student_metrics_eligibility": TableGrant(select=_all("student_metrics_eligibility")),
        # Written by triggers and `db-audit-purge` only: closed to every runtime role.
        "operator_audit_events": TableGrant(),
    },
    WORKER: {
        "users": TableGrant(),
        "subjects": TableGrant(),
        "enrollments": TableGrant(),
        "documents": TableGrant(
            select=_cols("id", "subject_id", "filename", "content_type", "status"),
            update=_cols("status", "chunks_count", "error_code", "error_message"),
        ),
        "document_chunks": TableGrant(
            insert=_cols(
                "document_id", "subject_id", "chunk_index", "page_number", "content", "embedding"
            ),
            select=_cols("id"),  # a one-row bulk insert is INSERT ... RETURNING id
        ),
        # Topics read from bookmarks, written in the final transaction and never touched again.
        "document_topic_sets": TableGrant(
            insert=_cols("document_id", "subject_id", "source", "revision"),
            select=_cols("document_id"),  # the insert may return its primary key
        ),
        "document_topics": TableGrant(
            insert=_cols("document_id", "position", "title", "start_page", "end_page"),
            select=_cols("id"),  # a bulk insert is INSERT ... RETURNING id
        ),
        "ingestion_jobs": TableGrant(
            select=_cols(
                "id",
                "document_id",
                "payload",
                "attempts",
                "locked_by",
                "locked_until",
                "available_at",
                "created_at",
            ),  # fmt: skip
            update=_cols("payload", "attempts", "locked_by", "locked_until", "updated_at"),
        ),
        "conversations": TableGrant(),
        "messages": TableGrant(),
        "message_sources": TableGrant(),
        "student_subject_preferences": TableGrant(),
        "practice_questions": TableGrant(),
        "practice_question_sources": TableGrant(),
        "practice_attempts": TableGrant(),
        "practice_attempt_answers": TableGrant(),
        "llm_usage_events": TableGrant(),
        "student_metrics_eligibility": TableGrant(),
        "operator_audit_events": TableGrant(),
    },
    CLI: {
        "users": TableGrant(
            select=_all("users"),
            insert=_cols("name", "email", "password_hash", "role"),
            # Change `admin-security`: the operator commands on administrators. Never the role,
            # the email or the name.
            update=_cols(
                "password_hash",
                "token_version",
                "disabled_at",
                # PR-2: enrol and reset the factor, clear its lock; never the last accepted step.
                "mfa_generation",
                "mfa_failed_count",
                "mfa_locked_until",
            ),
        ),
        "subjects": TableGrant(),
        "enrollments": TableGrant(),
        "documents": TableGrant(),
        "document_chunks": TableGrant(),
        "document_topic_sets": TableGrant(),
        "document_topics": TableGrant(),
        "ingestion_jobs": TableGrant(),
        # E9 (TD-058): the CLI role holds nothing on the conversation tables.
        "conversations": TableGrant(),
        "messages": TableGrant(),
        "message_sources": TableGrant(),
        "student_subject_preferences": TableGrant(),
        "practice_questions": TableGrant(),
        "practice_question_sources": TableGrant(),
        "practice_attempts": TableGrant(),
        "practice_attempt_answers": TableGrant(),
        "llm_usage_events": TableGrant(select=_all("llm_usage_events"), delete=True),
        # `approve-student` and `revoke-student`: the student id is inserted, never the time (the
        # column default is the database clock, so an approval cannot be backdated), and a row is
        # deleted. The audit trigger records both.
        "student_metrics_eligibility": TableGrant(
            select=_cols("student_id"),  # not even the time of an approval
            insert=_cols("student_id"),
            delete=True,
        ),
        "operator_audit_events": TableGrant(),
    },
}
