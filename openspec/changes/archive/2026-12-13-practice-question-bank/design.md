# Design

## Context

- `LLMService.generate(system_prompt, messages) -> str` wraps Gemini with a total deadline and a bounded number of requests; `metered(...)` records one call.
- Fragments are in `document_chunks` (`subject_id` denormalised, composite key to `documents`). Topics (`document_topics`) are page ranges of PDF documents.
- `prompt_builder.neutralize_delimiters` and `neutralize_markers` defuse context tags and citation markers in untrusted text.
- The API database role has a 30 s idle-in-transaction timeout.

## Goals / Non-Goals

**Goals:** reviewed, grounded questions with no student data; no change to the chat's behaviour.

**Non-Goals:** background jobs, streaming, structured-output features of the provider library, semantic quality scoring, reuse by students (next change).

## Decisions

1. **Provider unchanged.** Gemini with `CHAT_LLM_MODEL`, `CHAT_LLM_TIMEOUT_SECONDS` and `CHAT_LLM_MAX_ATTEMPTS`. No new setting for the model (owner decision of 2026-12-13).
2. **JSON as text, validated by us.** The prompt asks for a JSON array; the service strips a code fence, parses and validates each item with Pydantic. Alternative: the library's structured output, rejected because it changes the `LLMService` protocol and its fake for no gain in safety: the validation is needed anyway.
3. **Synchronous request.** One call, at most 10 questions. Alternative: a job on the ingestion worker, rejected for now: more tables and states, and the worker has no provider key. Revisit if real runs exceed the deadline.
4. **No transaction across the model call.** Check ownership, state and limits, read the fragments, end the transaction, call, then in a new transaction take a per-document advisory lock, re-check ownership, the document and the per-document limit, and insert. A row lock on `documents` is not possible: the API role has no `UPDATE` there, and granting it would widen its privileges. A rejected re-check stores nothing.
5. **Selection of fragments.** Ordered by `chunk_index`; if the selection exceeds 20 fragments or 12,000 characters, take them evenly spaced across it (deterministic). The prompt numbers them; an item cites numbers, mapped back to fragment ids.
6. **Two tables** (flagged for approval: data model).
   - `practice_questions`: `id`, `subject_id`, `document_id` (composite FK to `documents`, `ON DELETE CASCADE`), `state` (`draft`, `published`), `text`, `options` `text[]` (exactly 4), `correct_option` 0–3, `explanation`, `revision`, `topic_title`, `topic_start_page`, `topic_end_page` (all null or all set: a snapshot, not a foreign key, because replacing topics replaces their rows), `created_at`, `updated_at`. No user reference.
   - `practice_question_sources`: `question_id` (cascade), `chunk_id` (cascade), `page_number` snapshot; primary key on the pair.
   - Limits: text 500, option 200, explanation 1,000 characters.
   - Chunks of a `ready` document are only removed with it, so a question cannot lose its sources while it lives. No runtime role can delete chunks; the privilege matrix tests pin the deletions.
7. **Cascade instead of snapshot on document delete.** Alternative: keep questions with a dead source, as citations do. Rejected: a question whose material was withdrawn can no longer be checked.
8. **Metering purpose.** `llm_usage_events.purpose varchar(16) not null default 'chat'`, checked against `chat`, `practice`. The daily-attempt and monthly-cost figures keep counting every call.
9. **Routes** (the `GET` also returns the current topics of the document with their ids, because the topic routes do not expose them; the contract of those routes is unchanged) under `/subjects/{subject_id}`: `POST` (generate) and `GET` (list, bounded by the per-document cap) on `documents/{document_id}/practice-questions`, `PUT` and `DELETE practice-questions/{id}`, `POST practice-questions/{id}/publish` and `/unpublish`. Writes carry `revision`. The exact contract goes in `docs/api-spec.yml`.
10. **Privileges.** The API role gets `SELECT`, `INSERT`, `UPDATE`, `DELETE` on the questions and `SELECT`, `INSERT` on their sources; worker and CLI get nothing.
11. **Fake model.** `FakeLLMService` returns a fixed valid array for the practice prompt, so E2E runs without Gemini.

## Risks / Trade-offs

- [A wrong answer presented as correct] → drafts only, sources shown beside each question, explicit publish. Validation checks form, not truth.
- [Prompt injection in a document] → delimiters neutralised, output validated, drafts reviewed by a person; output is rendered as text, never as markup.
- [Document text leaking in logs or errors] → fixed log messages with identifiers and counts only.
- [Free-tier quota or provider errors] → bounded call, rate limit, clear error; real-model quality stays unmeasured until the owner authorises a run.
- [Two concurrent generations exceed the cap] → the re-check under the per-document advisory lock.

## Migration Plan

Migration `0017` (two tables, one column) with downgrade, then `db-grants`, then the code, also with the switch off. The downgrade drops the questions and the purpose column. No persistent database is migrated by this change.
