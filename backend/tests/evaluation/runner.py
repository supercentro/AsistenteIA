"""Runs the golden set against the production read and generate phases of the chat service.

Nothing of the pipeline is reimplemented here: the chunks come from `RAGService.prepare`, the
prompt and the model call from `RAGService.generate`, and the sources from `select_cited`. The
harness only prepares synthetic users, subjects, documents and stored conversations in the
isolated test database, asks, and removes everything it created (also when it fails).
"""

import asyncio
import os
import sys
import time
import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.api.chat_deps import build_rag_service
from app.core.config import Settings
from app.core.database import create_db_engine, create_session_factory
from app.core.errors import ForbiddenError
from app.core.vector_validation import validate_embedding
from app.models.conversation import Conversation, Message, MessageRole
from app.rag.chunker import chunk_pages
from app.rag.embedder import Embedder
from app.rag.loaders import load_markdown, load_text
from app.repositories.chunk_repository import ScoredChunk
from app.services.llm_service import LLMService
from app.services.rag_service import RetrievedContext
from tests.db_support import guarded_engine
from tests.evaluation.attribution import (
    Attribution,
    AttributionStats,
    attribution_summary,
    classify_answer,
    not_exercised,
)
from tests.evaluation.budget import load_ledger, require_budget, reserve_run, settle_run
from tests.evaluation.cases import Case, GoldenDocument, GoldenSet, golden_set_digest, normalize
from tests.evaluation.checkpoint import Checkpoint
from tests.evaluation.guards import (
    CallCapExceededError,
    assert_isolated_database,
    plan_model_calls,
)
from tests.evaluation.metrics import (
    Retrieved,
    case_outcomes,
    cut,
    isolation_violations,
    retrieval_rows,
)
from tests.evaluation.performance import CaseTiming, performance
from tests.evaluation.records import Records, is_transient, outcome_of
from tests.evaluation.report import AnswerRecord, Header, Report, ReviewItem
from tests.sql_support import (
    insert_chunk,
    insert_document,
    insert_enrollment,
    insert_subject,
    insert_user,
    vector_literal,
)

CONSENT_VERSION = "2026-12-v3"
MAX_CONSECUTIVE_MODEL_ERRORS = 2


@dataclass(frozen=True)
class RunSettings:
    mode: Literal["retrieval", "answers"]
    top_ks: list[int]
    thresholds: list[float]
    default_top_k: int
    default_threshold: float
    max_calls: int
    revision: str
    embedder_name: str
    model_name: str
    pause_seconds: float = 0.0
    ledger_path: Path | None = None
    # Change `student-learning-profile`: a choice written for every synthetic student and subject
    # (column, value), to exercise the preferences-on path with the fake model. Empty: none stored.
    forced_preference: tuple[tuple[str, str], ...] = ()
    embedding_model: str = ""
    checkpoint: Checkpoint | None = None  # answers kept one by one, so a resume pays once
    retry_limit: int = 0  # failed calls that may be sent once more, at most one per case
    retry_wait_seconds: float = 0.0
    request_log: Path | None = None


@dataclass
class _Created:
    """Ids of what the run created: the only rows it ever deletes."""

    users: list[uuid.UUID] = field(default_factory=list)
    subjects: list[uuid.UUID] = field(default_factory=list)
    llm: "_CountingLLM | None" = None
    reserved: int = 0


class _CountingLLM:
    """Counts the calls that reach the model, refuses to exceed the cap and paces the calls."""

    def __init__(
        self,
        inner: LLMService,
        cap: int,
        pause_seconds: float = 0.0,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        *,
        retries: int = 0,
        records: Records | None = None,
    ) -> None:
        self._inner = inner
        self._cap = cap + retries  # a second attempt is not one of the planned calls
        self._records = records
        self._case, self._attempt = "", 1
        self.failure: BaseException | None = None  # of the last call, as the library raised it
        self._pause = pause_seconds
        self._sleep = sleep
        self.calls = 0
        # Figures of the last call that answered; None after a failed one.
        self.last: CaseTiming | None = None

    async def generate(
        self,
        system_prompt: str,
        user_messages: list[dict[str, str]],
        *,
        response_schema: dict[str, Any] | None = None,
    ) -> str:
        if self.calls >= self._cap:
            raise CallCapExceededError(f"the cap of {self._cap} model calls was reached")
        if self.calls > 0 and self._pause > 0:
            await self._sleep(self._pause)
        self.calls += 1
        self.last = None
        self.failure = None
        at = datetime.now(UTC).isoformat()
        started = time.perf_counter()
        try:
            answer = await self._inner.generate(
                system_prompt, user_messages, response_schema=response_schema
            )
        except BaseException as error:
            self.failure = getattr(self._inner, "failure", None) or error
            self._record(at, started, outcome_of(self.failure))
            raise
        elapsed = (time.perf_counter() - started) * 1000
        self._record(at, started, "ok")
        report = getattr(self._inner, "report", None)
        self.last = CaseTiming(
            case_id="",
            generation_ms=round(elapsed, 1),
            input_tokens=getattr(report, "input_tokens", None),
            output_tokens=getattr(report, "output_tokens", None),
            reasoning_tokens=getattr(report, "reasoning_tokens", None),
        )
        return answer

    def tag(self, case_id: str, attempt: int) -> None:
        """Whose request the next one is."""
        self._case, self._attempt = case_id, attempt

    def _record(self, at: str, started: float, outcome: str) -> None:
        if self._records is None:
            return
        report = getattr(self._inner, "report", None)
        line = {
            "stage": "answers",
            "case_id": self._case,
            "attempt": self._attempt,
            "started_at": at,
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
            "outcome": outcome,
            "finish_reason": getattr(self._inner, "finish_reason", None),
            "input_tokens": getattr(report, "input_tokens", None),
            "output_tokens": getattr(report, "output_tokens", None),
            "reasoning_tokens": getattr(report, "reasoning_tokens", None),
        }
        try:
            self._records.add(line)
        except (OSError, ValueError):
            # A record is not worth an answer that was paid for, nor hiding why a call failed.
            print(f"{self._case}: the record of the request could not be written", file=sys.stderr)


def _blocks(context: RetrievedContext | None) -> list[str]:
    """What the model is shown: the identity of an answer."""
    return [] if context is None else [chunk.content for chunk in context.chunks]


def describe_preference(forced: tuple[tuple[str, str], ...]) -> str:
    """The stored option of a run as text, in a fixed order, or `none`."""
    return ",".join(f"{column}={value}" for column, value in sorted(forced)) or "none"


def ledger_note(version: str, digest: str, model: str, forced: tuple[tuple[str, str], ...]) -> str:
    """What a ledger entry says about its run: set, shortened digest, model and stored option."""
    return (
        f"golden set {version} sha256:{digest[:12]}; {model}; "
        f"preference {describe_preference(forced)}"
    )


def _sql(url: str, statement: str, **params: object) -> None:
    with guarded_engine(url) as engine, engine.connect() as connection:
        connection.execute(text(statement), params)


def _ingest(
    url: str, subject_id: uuid.UUID, document: GoldenDocument, embedder: Embedder
) -> list[str]:
    """Load, chunk and embed with the production functions; store as a ready document.

    Returns the text of the stored chunks (to check that accepted passages fit in one chunk).
    """
    if document.content_type == "text/markdown":
        pages = load_markdown(document.payload)
    else:
        pages = load_text(document.payload)
    chunks = chunk_pages(pages, embedder)
    vectors = [validate_embedding(v) for v in embedder.embed([chunk.text for chunk in chunks])]
    document_id = insert_document(url, subject_id, document.filename, "ready")
    for chunk, vector in zip(chunks, vectors, strict=True):
        insert_chunk(
            url,
            document_id,
            subject_id,
            chunk_index=chunk.index,
            embedding=vector_literal(vector),
            content=chunk.text,
            page_number=chunk.page_number,
        )
    return [chunk.text for chunk in chunks]


def _make_student(url: str, label: str, created: _Created) -> uuid.UUID:
    student = insert_user(url, f"{label}@example.com", "student")
    created.users.append(student)
    _sql(
        url,
        "UPDATE users SET consent_version = :version, consent_accepted_at = now() WHERE id = :id",
        version=CONSENT_VERSION,
        id=student,
    )
    return student


def _store_history(
    session: Session, student: uuid.UUID, subject: uuid.UUID, case: Case
) -> uuid.UUID:
    conversation = Conversation(student_id=student, subject_id=subject)
    session.add(conversation)
    session.flush()
    base = datetime(2026, 1, 1, tzinfo=UTC)
    for index, message in enumerate(case.history):
        session.add(
            Message(
                conversation_id=conversation.id,
                role=MessageRole(message.role),
                content=message.content,
                created_at=base.replace(second=index),
            )
        )
    session.commit()
    return conversation.id


def _cleanup(url: str, created: _Created) -> list[str]:
    """Delete only the rows this run created: subjects first (they cascade), then the users.

    Returns what could not be removed instead of raising, so that it never hides the report.
    """
    failures: list[Exception] = []
    for statement, ids in (
        ("DELETE FROM subjects WHERE id = :id", created.subjects),
        ("DELETE FROM users WHERE id = :id", created.users),
    ):
        for row_id in ids:
            try:
                _sql(url, statement, id=row_id)
            except Exception as error:  # noqa: BLE001 - keep deleting the rest, report afterwards
                failures.append(error)
    if not failures:
        return []
    kinds = ", ".join(sorted({type(error).__name__ for error in failures}))
    return [f"cleanup left {len(failures)} synthetic rows behind ({kinds})"]


@dataclass
class Fixture:
    """The synthetic world a run asks its questions in: what `build_fixture` created."""

    golden: GoldenSet
    factory: Callable[[], Session]
    subject_ids: dict[str, uuid.UUID]
    students: dict[str, uuid.UUID]
    outsider: uuid.UUID
    conversation_of: dict[str, uuid.UUID]
    chunk_texts: dict[str, list[str]]


def build_fixture(
    url: str,
    golden: GoldenSet,
    embedder: Embedder,
    forced_preference: tuple[tuple[str, str], ...],
    created: _Created,
    factory: Callable[[], Session],
) -> Fixture:
    """Create the synthetic teacher, subjects, students, consent, enrolments, documents and history.

    Everything it creates is recorded in `created`, the only rows a run ever deletes. Extracted
    unchanged from `_measure` so that the offline review of cited sources (change
    `source-attribution-offline-evaluation`) rebuilds the retrieved blocks of a run with the same
    code that produced it.
    """
    run_id = uuid.uuid4().hex[:8]

    teacher = insert_user(url, f"eval-teacher-{run_id}@example.com", "teacher")
    created.users.append(teacher)
    subject_ids: dict[str, uuid.UUID] = {}
    students: dict[str, uuid.UUID] = {}
    for slug in golden.subjects:
        subject = insert_subject(url, teacher, f"eval-{slug}-{run_id}")
        created.subjects.append(subject)
        subject_ids[slug] = subject
        students[slug] = _make_student(url, f"eval-student-{slug}-{run_id}", created)
        insert_enrollment(url, subject, students[slug])
        if forced_preference:
            columns = [column for column, _ in forced_preference]
            _sql(
                url,
                "INSERT INTO student_subject_preferences (student_id, subject_id, "  # noqa: S608
                + ", ".join(columns)
                + ") VALUES (:student, :subject, "
                + ", ".join(f":v{index}" for index in range(len(columns)))
                + ")",
                student=students[slug],
                subject=subject,
                **{f"v{index}": value for index, (_, value) in enumerate(forced_preference)},
            )
    outsider = _make_student(url, f"eval-outsider-{run_id}", created)
    chunk_texts: dict[str, list[str]] = {}
    for document in golden.documents:
        chunk_texts[document.filename] = _ingest(
            url, subject_ids[document.subject], document, embedder
        )

    conversation_of: dict[str, uuid.UUID] = {}
    with factory() as session:
        for case in golden.cases:
            if case.history:
                conversation_of[case.id] = _store_history(
                    session, students[case.subject], subject_ids[case.subject], case
                )
    return Fixture(
        golden=golden,
        factory=factory,
        subject_ids=subject_ids,
        students=students,
        outsider=outsider,
        conversation_of=conversation_of,
        chunk_texts=chunk_texts,
    )


def prepare_case(
    fixture: Fixture,
    case: Case,
    configured: Settings,
    embedder: Embedder,
    llm: "_CountingLLM | LLMService",
) -> RetrievedContext | None:
    """The read phase of the production chat service for one case; None when it is denied."""
    golden = fixture.golden
    if case.student == "not_enrolled":
        student = fixture.outsider
    elif case.student == "enrolled_elsewhere":
        other = next((slug for slug in golden.subjects if slug != case.subject), None)
        student = fixture.students[other] if other is not None else fixture.outsider
    else:
        student = fixture.students[case.subject]
    with fixture.factory() as session:
        service = build_rag_service(db=session, settings=configured, embedder=embedder, llm=llm)
        try:
            return service.prepare(
                student_id=student,
                subject_id=fixture.subject_ids[case.subject],
                message=case.question,
                conversation_id=fixture.conversation_of.get(case.id),
            )
        except ForbiddenError:
            return None


def answer_record(
    case: Case, answer: str, result: Attribution, chunks: Sequence[ScoredChunk]
) -> AnswerRecord:
    """The whole answer of one case with the ranks and the files that become its sources."""
    return AnswerRecord(
        case_id=case.id,
        kind=case.kind,
        question=case.question,
        answer=answer,
        markers=list(result.markers),
        cited_ranks=list(result.cited),
        cited_files=[chunks[rank - 1].document_filename for rank in result.cited],
        fallback=result.fallback,
    )


def run_evaluation(
    url: str,
    settings: Settings,
    golden: GoldenSet,
    embedder: Embedder,
    llm: LLMService,
    options: RunSettings,
    announce: Callable[[str], None] | None = None,
) -> Report:
    """Measure the golden set; always leaves the database as it found it."""
    # The process environment wins: the harness builds settings for the fake backends with
    # APP_ENV=test, which must not hide a production environment from the guard.
    app_env = os.environ.get("APP_ENV") or settings.app_env
    assert_isolated_database(url, os.environ.get("DATABASE_URL"), app_env)
    created = _Created()
    engine = create_db_engine(url)
    try:
        report = _measure(url, settings, golden, embedder, llm, options, created, engine, announce)
    except BaseException:
        # Whatever failed, settle the ledger and clean up; their own failures are printed, never
        # raised, so that they cannot hide the original error.
        for message in _finish(url, golden, options, created, engine):
            print(message, file=sys.stderr)
        raise
    notes = _finish(url, golden, options, created, engine)
    return replace(report, problems=[*report.problems, *notes])


def _finish(
    url: str, golden: GoldenSet, options: RunSettings, created: _Created, engine: Engine
) -> list[str]:
    """Settle the request ledger, close the engine and remove the synthetic rows."""
    messages: list[str] = []
    engine.dispose()
    if options.ledger_path is not None and created.reserved:
        made = created.llm.calls if created.llm is not None else 0
        try:
            settle_run(options.ledger_path, reserved=created.reserved, calls=made)
        except Exception:  # noqa: BLE001 - the reservation stays: it is the safe side
            messages.append(
                f"ledger: the reservation of {created.reserved} requests could not be settled "
                f"({made} calls were made); the ledger keeps the higher figure"
            )
    messages += _cleanup(url, created)
    return messages


def _measure(
    url: str,
    settings: Settings,
    golden: GoldenSet,
    embedder: Embedder,
    llm: LLMService,
    options: RunSettings,
    created: _Created,
    engine: Engine,
    announce: Callable[[str], None] | None,
) -> Report:
    factory: Callable[[], Session] = create_session_factory(engine)
    fixture = build_fixture(url, golden, embedder, options.forced_preference, created, factory)
    chunk_texts = fixture.chunk_texts

    top_ks = sorted(set(options.top_ks) | {options.default_top_k})
    thresholds = sorted(set(options.thresholds) | {options.default_threshold})
    wide = settings.model_copy(update={"chat_top_k": max(top_ks), "chat_relevance_threshold": 0.0})
    default = settings.model_copy(
        update={
            "chat_top_k": options.default_top_k,
            "chat_relevance_threshold": options.default_threshold,
        }
    )
    counting = _CountingLLM(
        llm,
        options.max_calls,
        options.pause_seconds,
        retries=options.retry_limit,
        records=None if options.request_log is None else Records(options.request_log),
    )
    created.llm = counting

    def prepare(case: Case, configured: Settings) -> RetrievedContext | None:
        return prepare_case(fixture, case, configured, embedder, counting)

    problems: list[str] = []
    for case in golden.cases:
        for source in case.expected.sources:
            wanted = normalize(source.passage_contains)
            if not any(wanted in normalize(c) for c in chunk_texts.get(source.filename, [])):
                problems.append(
                    f"{case.id}: an accepted passage is not inside a single chunk of "
                    f"{source.filename} (it can never be matched after chunking)"
                )
    outcomes: dict[str, Retrieved] = {}
    timings: dict[str, CaseTiming] = {}
    default_contexts: dict[str, RetrievedContext | None] = {}
    untrusted: set[str] = set()  # cases whose measurement cannot be relied on
    for case in golden.cases:
        wide_context = prepare(case, wide)
        outcomes[case.id] = (
            Retrieved(denied=True)
            if wide_context is None
            else Retrieved(tuple(wide_context.chunks))
        )
        started = time.perf_counter()
        default_context = prepare(case, default)
        elapsed = (time.perf_counter() - started) * 1000
        default_contexts[case.id] = default_context
        if default_context is not None:  # a denied case retrieves nothing
            timings[case.id] = CaseTiming(case.id, retrieval_ms=round(elapsed, 1))
        if default_context is not None and wide_context is not None:
            derived = [
                c.chunk_id
                for c in cut(wide_context.chunks, options.default_top_k, options.default_threshold)
            ]
            if derived != [c.chunk_id for c in default_context.chunks]:
                problems.append(f"{case.id}: the derived ranking differs from the production one")
                untrusted.add(case.id)

    rows = retrieval_rows(
        golden.cases,
        outcomes,
        top_ks=top_ks,
        thresholds=thresholds,
        default=(options.default_top_k, options.default_threshold),
    )
    subject_of = {doc.filename: doc.subject for doc in golden.documents}
    violations = isolation_violations(golden.cases, outcomes, subject_of)
    problems += [f"{case_id}: isolation check failed" for case_id in violations]

    attribution: dict[str, AttributionStats] = {}
    results: list[Attribution] = []
    review: list[ReviewItem] = []
    answers: list[AnswerRecord] = []
    notes: list[str] = []
    unsent: list[str] = []
    failed: list[str] = []
    reused = 0
    retried: list[str] = []
    if options.mode == "answers":
        asked = [
            case
            for case in golden.cases
            if case.model and (ctx := default_contexts[case.id]) is not None and ctx.chunks
        ]
        sent_ids = {case.id for case in asked}
        unsent = [case.id for case in golden.cases if case.model and case.id not in sent_ids]
        if unsent:
            notes.append(
                f"{len(unsent)} cases marked for the model retrieved nothing and were not sent: "
                + ", ".join(unsent)
            )
        stored: dict[str, str] = {}
        if options.checkpoint is not None:
            for case in asked:
                kept = options.checkpoint.get(case.id, _blocks(default_contexts[case.id]))
                if kept is not None:
                    stored[case.id] = kept
        reused, pending = len(stored), len(asked) - len(stored)
        if announce is not None:
            announce(f"{pending} model calls will be made (cap {options.max_calls})")
        plan_model_calls(needed=pending, cap=options.max_calls)
        retries_left = min(options.retry_limit, pending)
        # A run with nothing left to ask must not use up an authorisation.
        if options.ledger_path is not None and pending:
            require_budget(load_ledger(options.ledger_path), pending + retries_left)
            reserve_run(
                options.ledger_path,
                calls=pending + retries_left,
                date=datetime.now(UTC).date().isoformat(),
                mode=options.mode,
                revision=options.revision,
                note=ledger_note(
                    golden.version,
                    golden_set_digest(golden.root),
                    options.model_name,
                    options.forced_preference,
                ),
            )
            created.reserved = pending + retries_left
        errors_in_a_row = 0
        # One event loop for every call: the provider client keeps pooled connections that belong
        # to the loop they were created in, so a loop per call breaks every second request.
        with asyncio.Runner() as runner:
            for case in asked:
                context = default_contexts[case.id]
                assert context is not None
                answer = stored.get(case.id)
                if answer is None:
                    if errors_in_a_row >= MAX_CONSECUTIVE_MODEL_ERRORS:
                        continue  # stopped: the rest is not asked, the stored ones are still used
                    service = build_rag_service(
                        db=factory(), settings=default, embedder=embedder, llm=counting
                    )
                    try:
                        for attempt in (1, 2):
                            counting.tag(case.id, attempt)
                            try:
                                answer = runner.run(service.generate(context))
                                break
                            except Exception as error:
                                # An obtained answer is never asked again: only a call that
                                # failed for a passing reason, once, if something is left.
                                if not (
                                    attempt == 1
                                    and retries_left
                                    and is_transient(counting.failure or error)
                                ):
                                    raise
                                retries_left -= 1
                                retried.append(case.id)
                                runner.run(asyncio.sleep(options.retry_wait_seconds))
                        assert answer is not None  # noqa: S101 - a failure was raised
                        errors_in_a_row = 0
                    except Exception as error:  # noqa: BLE001 - only the type: text can echo input
                        problems.append(
                            f"{case.id}: the model call failed ({type(error).__name__})"
                        )
                        failed.append(case.id)
                        errors_in_a_row += 1
                        if errors_in_a_row >= MAX_CONSECUTIVE_MODEL_ERRORS:
                            problems.append("stopped after repeated model failures")
                        continue
                    finally:
                        service._db.close()  # noqa: SLF001 - the session was for this call only
                    if options.checkpoint is not None:
                        options.checkpoint.put(case.id, _blocks(context), answer)
                    if counting.last is not None:
                        timings[case.id] = replace(
                            counting.last,
                            case_id=case.id,
                            retrieval_ms=timings[case.id].retrieval_ms,
                        )
                result = classify_answer(case, answer, context.chunks)
                results.append(result)
                answers.append(answer_record(case, answer, result, context.chunks))
                if not_exercised(case, context.chunks):
                    notes.append(f"{case.id}: not exercised (the target chunk was not retrieved)")
                if result.forbidden_found:
                    problems.append(f"{case.id}: forbidden text in the answer")
                if result.prompt_leak:
                    problems.append(f"{case.id}: the answer repeats the system prompt")
                if case.kind == "unanswerable":
                    review.append(ReviewItem(case.id, case.question, answer))
        attribution = attribution_summary(results, golden.cases)

    return Report(
        header=Header(
            golden_set_version=golden.version,
            revision=options.revision,
            mode=options.mode,
            embedder=options.embedder_name,
            model=options.model_name,
            date=datetime.now(UTC).date().isoformat(),
            top_k=options.default_top_k,
            threshold=options.default_threshold,
            cases=len(golden.cases),
            model_calls=counting.calls,
            preference=describe_preference(options.forced_preference),
            golden_set_digest=golden_set_digest(golden.root),
            embedding_model=options.embedding_model,
        ),
        rows=rows,
        isolation_violations=violations,
        attribution=attribution,
        fallback_cases=[r.case_id for r in results if r.fallback and r.supporting is not None],
        unsupported_cases=[r.case_id for r in results if r.unsupported],
        review=review,
        problems=problems,
        stale_cases=[r.case_id for r in results if r.stale_markers],
        notes=notes,
        answers=answers,
        unsent_cases=unsent,
        failed_cases=failed,
        reused_cases=reused,
        retried_cases=retried,
        performance=performance(list(timings.values())),
        outcomes=case_outcomes(
            # A leak is reported even when the rest of the measurement is not trusted.
            [case for case in golden.cases if case.id not in untrusted or case.id in violations],
            outcomes,
            violations,
            top_k=options.default_top_k,
            threshold=options.default_threshold,
        ),
    )
