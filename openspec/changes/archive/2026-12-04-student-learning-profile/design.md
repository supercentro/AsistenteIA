# Design

## Context

See `proposal.md` for the motivation. Verified in the code of `main` at `3ce5055` (read, nothing run):

- The chat is built in three phases (`RAGService.prepare`, `generate`, `persist`). The read phase checks consent and enrolment, then calls `rollback()` to return the connection before embedding (`rag_service.py:137`). `generate` builds the messages with `build_prompt(history, chunks, user_message, max_history)` and calls the model once. `SYSTEM_PROMPT` is a constant; the context is delimited by `<CONTEXT>`; a citation is `[n]` read by `_CITATION_PATTERN`.
- The store step of the chat takes, in this order, the advisory lock of the student and the subject (`EnrollmentRepository.lock_student_subject`, no table privilege needed, "at most one, taken first") and the shared lock of the user row (`lock_for_consent_read`). The removal of an enrolment takes the same advisory lock first (`delete_for_teacher_subject`), then the row of the subject, then the row of the enrolment; `tests/integration/test_enrollment_single_delete_path.py` guards that single path.
- The evaluation harness (`backend/tests/evaluation`) calls the production `RAGService.prepare`, `generate`, `build_prompt` and `select_cited`, so the prompt of a student without preferences must stay identical for the harness to measure the same thing.
- Experimental features are switched off by a setting checked after the role (`require_teacher_activity`) and by a public build-time flag (`frontend/src/lib/features.ts`).
- Erasure (`personal-data-erasure`, merged and archived): deleting an account relies on foreign keys; `tests/integration/test_user_references.py` fails until every table that refers to `users` is declared with its rule. Withdrawal empties `consent_version`; the chat is refused until a new acceptance.
- Privileges are a matrix in `backend/app/db_privileges.py` verified by `db-verify`, an inventory of the code's statements and role-bound suites. The next migration is `0011`.
- The roadmap asks memory to be "visible, editable, deletable, off by default or opt-in (R-D10)". The R-D10 opinion on profiling is deferred to real data and still blocks any real use. The answers baseline with the real model is blocked (no Gemini here), so a change of the prompt must state what it could not measure.

## Goals / Non-Goals

**Goals:** an optional, per-student and per-subject, closed-set choice that the student controls completely; no change at all for a student who stores nothing; no change to retrieval, citations, cost or the RAG experiments; erasure, isolation and concurrency proven by tests from the first Pull Request.

**Non-Goals:** inference, memory or any model-made profile; free text; teacher visibility or aggregates; reuse of the choices across subjects; suggestions, reminders or exercises; a new consent record; deployment or any change to a persistent database.

## Owner decisions of 2026-12-02 (recorded; details in `reports/2026-12-02-owner-decisions-and-review-resolution.md`)

| Item | Decision |
|---|---|
| Q1, R-D1, R-D7, R-D10 | Scope exclusively experimental, switched off by default, fictitious data. **R-D1** is extended to this slice alone (explicit explanation preferences); **R-D7** approves the data-model addition (Q10); **R-D10** (legal opinion on profiling) is deferred for this slice with fictitious data and **still blocks any real student**. Each is recorded in `docs/roadmap.md` and in a debt row at implementation (tasks 0.4 and 7.1); `docs/base-standards.md` §8 and the context of `openspec/config.yaml` are edited then, with this approval, never during planning |
| Q3 | Current consent plus an explicit notice at every save |
| Q4 | Keep the policy version `2026-10-v1` provisionally; no real student is enabled; a debt row says "raise the version before real use" |
| Q5 | Preferences are deleted when the student is unenrolled; no silent reactivation |
| Q6 | Saving or changing needs current consent |
| Q10 | The table and migration `0011` of P3 and P8 are approved for the design, not executed |
| M1 | The two deletion routes stay reachable with the switch off |
| M3 | Transactional guarantees and concurrency tests (P13) |
| `PUT` | 200 with the updated representation; 404 for lack of access; 403 for lack of consent |
| Delete all | `DELETE /users/me/preferences` stays |
| Prompt sentences | No outside knowledge and no number that can be read as a citation (P2) |

## Decisions

### P1. Scope (approved)
Only explicit preferences about how to explain, chosen by the student from closed options; optional; per student and subject; visible, editable, deletable; no inference of understanding, performance or difficulty; no AI-generated memory; the chat unchanged without preferences; the RAG unchanged.

### P2. Options and constant sentences
Two dimensions, two values each; `null` means "no preference" and is the default. The sentences are constants in code (English); the values pick them; nothing else reaches the prompt.

| Field | Values | Sentence |
|---|---|---|
| `answer_length` | `brief` | "Keep the answer short: give the direct answer first, in a few sentences, and still mark the context blocks you used." |
| | `detailed` | "Give a thorough answer that explains, using only the provided context, the reasoning behind each step." |
| `explanation_style` | `step_by_step` | "Explain step by step, in order, using words such as first, then and finally. Do not number the steps with square brackets; keep marking the context blocks you used with their markers." |
| | `with_examples` | "Illustrate each idea with an example taken from the provided context when it contains one; never add an example from outside the context." |

Preamble: "The student asked for the following style of explanation. It concerns form only: the rules above about answering only from the context and marking the blocks used with [n] always prevail." Properties checked by tests: no sentence asks for knowledge beyond the context; neither the preamble nor any value sentence contains text that `_CITATION_PATTERN` reads as a marker (the preamble's `[n]` has no digits, so it is not one); every value maps to exactly one sentence. The option set and wording (Q2, Q9) are approved in the first review and block the merge, not the start. The sentence table is tested by exact snapshot, not by keyword, so a change of wording is a visible change of the test.

### P3. Storage: one row, two nullable columns, `CHECK` constraints (approved, Q10)
Table `student_subject_preferences`: `id` uuid PK; `student_id` → `users` and `subject_id` → `subjects`, both `ON DELETE CASCADE`; `answer_length` and `explanation_style` as `varchar(16)` nullable with `CHECK (... IN (...))`; `ck_..._not_all_null` (a row carries at least one choice, so "both null" means "no row"); `id` and `created_at` with server defaults (`gen_random_uuid()`, `now()`, fetched values, so the grant of `INSERT` omits them) and `updated_at` with a server default `now()` that the code sets again on each replacement (it holds the `UPDATE` grant); `UNIQUE (student_id, subject_id)`; index on `subject_id` for the cascade. Rejected: a JSON column, key/value rows, PostgreSQL enum types.

### P4. API (contract proposed, not edited yet)
- `GET` and `PUT` `/api/v1/subjects/{subject_id}/preferences`: both answer 200 with `{subject_id, answer_length, explanation_style, updated_at}`; `GET` of a student with nothing stored returns nulls. `PUT` replaces both columns, a missing key counts as null, and both null leaves no row (200 with nulls).
- `DELETE /api/v1/subjects/{subject_id}/preferences`: 204, also when nothing is stored.
- `DELETE /api/v1/users/me/preferences`: 204, every subject, enrolled or not.
- Order of the checks: role (401, 403) → switch (404, for `GET` and `PUT` only) → consent (`PUT` only, 403 `CONSENT_REQUIRED`, before enrolment as in the chat) → enrolment (404 for not enrolled or unknown subject, the same answer, as for subject reads; the chat answers 403 to a non-enrolled student because it checks consent first and its contract predates this convention, and this difference is deliberate: a preferences route has no reason to reveal that a subject exists).
- 422 without echoing values; 500 for a refused write; 503 for an uncertain outcome. Alternatives rejected: `PATCH` per field (ambiguous removal), a collection under `/users/me` (loses the subject scoping).

### P5. Prompt integration
A pure function maps the two values to the constants; `build_prompt` gains an optional argument and, only when it holds at least one value, inserts the paragraph between `SYSTEM_PROMPT` and `<CONTEXT>`. With none, the returned list equals today's (compared with a snapshot taken on `main`). The read phase reads the row **before its `rollback()`**, in the same session as the consent and enrolment checks, and hands plain values to `RetrievedContext`; `generate` stays free of the database; the no-material path never calls the model; retrieval keeps the message alone as its query. A failed read is classified like the other reads of the turn (500 or 503): it is never swallowed and the turn never continues as if there were no preferences.

### P6. Experimental switch and deletion with the switch off (M1)
`STUDENT_PREFERENCES_ENABLED` (default `false`, in `.env.example`) and `VITE_STUDENT_PREFERENCES_ENABLED`. Off: `GET` and `PUT` answer 404 after the role check, the read phase does not query the table, and **both deletion routes keep working** (they only remove data the student owns). **The migration and the grants are always required before this code runs**, switch on or off: the removal of an enrolment deletes the student's row and therefore needs the table and its `DELETE` grant (a teacher's unenrolment would answer 500 without them), and so do the two deletion routes. With the switch off the code still skips every other use of the table. The interface switch is a public build flag: it hides the panel and the account action; if an installation switches the capability off after use, the deletion is still available through the API (decision Q11 below asks whether the account action must stay visible in that case).

### P7. Retention, erasure, withdrawal and restore (Q5)
A row lasts until the student replaces or deletes it, the student is unenrolled from the subject (the same transaction, inside `delete_for_teacher_subject`, after its advisory lock, inside its savepoint and only when the enrolment was actually deleted; `test_enrollment_single_delete_path.py` does not match a `delete` of the preferences and stays compatible, and the new syntax-tree test must allow that statement there and in the preferences repository), or the account or the subject is deleted (foreign keys). Re-enrolment starts with no row: no silent reactivation. Withdrawal keeps rows and the chat is refused anyway. Delete-all stays: it removes everything at once, also after a withdrawal. A restore of a backup brings deleted rows back (TD-085 gains the preferences). `test_user_references.py` is updated in the same Pull Request (`student_id`, `CASCADE`) with a new sibling check for `subject_id`.

### P8. Privileges, migration and guards (planned, not executed)
Migration `0011` creates the table; `db-migrate` applies the matrix: API role `SELECT`, `INSERT (student_id, subject_id, answer_length, explanation_style)`, `UPDATE (answer_length, explanation_style, updated_at)`, `DELETE`; worker and CLI nothing. Tests and registries to update or add: `KNOWN_COLUMNS` and `MATRIX`; the inventory (a spike or test must prove that it sees `insert(...).from_select(...).on_conflict_do_update(...)`; if it does not, the statement is written in a form it can see); `test_least_privilege_coverage.py`, `test_endpoint_commits.py`, `test_fetched_value_columns.py` (the `created_at` entry), `test_api_contract.py`, `test_commit_failure_responses.py`, `test_worker_settings.py`; the role-bound scenarios per route; the migration tests. A syntax-tree test, like `test_user_delete_guard.py`, requires every `delete(StudentSubjectPreference)` to carry a `student_id` predicate (a missing one would delete everybody's rows), with its mutation check. Nothing is applied to a persistent database; `0011` and its grants follow the order of `0010` and need their own authorisation and a verified backup.

### P9. Prompt-injection and data leakage
Stored values are constrained twice (API validation, `CHECK`) and only select constants. The test of a value outside the set read from a row needs either a fake repository or dropping the `CHECK` on a disposable database: the plan says which. Logs hold identifiers, never a choice; errors never echo the value; nothing reaches teachers; aggregate figures and their minimum group are untouched.

### P10. Controls against regressions in answers and citations
1. **Prompt identity**: with no preferences, or the switch off, `build_prompt` output equals the snapshot of `main` (mutation: leaving the paragraph in must fail it).
2. **Structure** per value and per pair: unchanged grounding text first, constant sentences only, outside `<CONTEXT>`; delimiters, markers and history neutralised as before; the sentence properties of P2.
3. **Retrieval, sources and cost**: the embedded text, the chunks, `select_cited`, the stored sources and messages, the response body and one model call per turn are equal with and without preferences; no model call without material.
4. **Offline evaluation with the fake model**: before and after with nothing stored must be identical (this proves the "no preferences" path only); then a run with a **forced preference** exercises the mechanics of the preferences-on path (prompt structure and unchanged retrieval and attribution mechanics). The report states that neither run says how a real model behaves.
5. **Not measurable here**: the effect of "short", "detailed", "step by step" or "with examples" on a real model. Decision Q8 asks whether to authorise a free-tier comparison on fictitious data **before the switch is used outside development**, with this proposed criterion: per preference, the share of golden-set answers with a valid marker and the fallback share must not worsen by more than a margin the owner sets (5 percentage points is proposed), and unsupported sources, forbidden mentions and prompt leaks must not increase.

### P11. Delivery
One change, two Pull Requests: PR 1 backend (migration, model, repository, service, routes, switch, prompt, unenrolment change, privileges, contract and docs, evidence); PR 2 frontend (panel with the notice, account action, copy, policy text, switch, Playwright). Branches `feature/student-learning-profile` and `feature/student-learning-profile-ui`, each with failing-first tests, independent review and evidence.

### P12. Frontend (second Pull Request)
Panel in `ChatPage`: two radio groups with "no preference", save and remove actions, the notice next to the save action every time (Q3), states and errors like the account page (`outcomeUnknown`, 401, 403 `CONSENT_REQUIRED`, 404 as "not enrolled"), nothing in browser storage, the question request body unchanged. "Mi cuenta" gains the delete-all action, also for a held student. The Spanish copy and the policy draft lines (what is stored, what is sent to Gemini, how to delete, removal at unenrolment) are approved by the owner before merge.

### P13. Concurrency and transactions (M3)
`PUT`: one transaction that takes, in this order, the advisory lock of (student, subject), the shared lock of the user row (`lock_for_consent_read`), then reads the consent and the enrolment, then upserts, then commits explicitly before answering. The unenrolment takes the same advisory lock first and deletes the preference row in its transaction. This is the order of the chat store step, so no new order exists. Consequences: unenrolment first gives 404 and no row; `PUT` first gives a row that the unenrolment then removes; a withdrawal either waits for the `PUT` (the row stays, the chat is refused anyway) or is seen (403); an account deletion waits for the shared lock or the `PUT` finds no user (401); a deleted subject makes the foreign key refuse (404); two `PUT` end with one row. `FOR SHARE` on the enrolment row is **not** used (it would need an `UPDATE` grant on `enrollments`). Deadlocks are not assumed away: the tests of task 1.1 use real rows and real locks in both orders and under the three roles, as the erasure change did, and include the pair **unenrolment against account deletion**: an account deletion takes no advisory lock and PostgreSQL fires the foreign-key cascades in an order the code does not choose, so the unenrolment (enrolment row, then preference row) could cross the deletion. If that test fails, the unenrolment takes the user row `FOR KEY SHARE` first (the API role holds `UPDATE` on columns of `users`); reordering the two deletes does not fix it. Delete-all against a concurrent `PUT` is also covered: a `PUT` committed after the deletion survives.

## Decisions that need the owner

| ID | Decision | State |
|---|---|---|
| Q1, Q3, Q4, Q5, Q6, Q10 | see the table of recorded decisions | **approved 2026-12-02** |
| Q2 | The option set of P2 | **approved 2026-12-03** (four closed options) |
| Q9 | The constant sentences and the preamble of P2 (rewritten after the review) | **approved 2026-12-03**, with the `step_by_step` sentence reworded so that it no longer opens with a prohibition about bracketed numbers (it now says not to number the steps with square brackets and to keep marking the context blocks used) |
| Q7 | Two Pull Requests (backend, then frontend) | **done 2026-12-03/04**: carried out as recommended on the owner's instructions for each increment, PR 1 (#49, merge `8ac9a34`) and PR 2 (#50, merge `ebb11d0`); it was never blocking |
| Q8 | Real-model comparison with the criterion of P10.5 | **still open** (it blocks any use outside development, TD-087 (d)). On 2026-12-04 the owner split task 3.4: the offline evaluation is closed here (fake model; the real-model effect is not measured) and the comparison is planned, not started, in the independent change `student-preferences-real-model-evaluation`, which needs the owner's decisions E1 to E5 before any real call |
| Q11 | With the capability switched off in the interface build, must the account-page action "delete all my preferences" stay visible to students? Alternatives: (a) yes, always, with copy that works without the feature; (b) no, only the API stays (operators and API clients), recorded as debt | **approved 2026-12-03**: (a) the action stays visible and available with the interface switch off; the panel to read or edit exists only with the switch on |
| Q12 | Code running before the migration and the grants: the two deletion routes **and every teacher's unenrolment** answer 500. Accept as a deployment-order condition (as for `0010`), or make the cleanup tolerate a missing table | **approved 2026-12-03**: accepted as a deployment-order condition for a future deploy (operations guide; unenrolment tested after the migration) |
| Q13 | Rows that survive a restore or a code rollback for a student who is no longer enrolled would be applied again on re-enrolment: accept as recorded debt (TD-085 text), or ignore a row older than the enrolment in the chat read | **approved 2026-12-03**: kept as open debt (TD-087 (f)); no guard now; real use stays disabled |
| Q14 | A rate limit for `PUT` and the deletions (one row per student and subject bounds the data; none is proposed) | **approved 2026-12-03**: no rate limit in this slice |

## Risks / Trade-offs

- **A preference weakens grounding or citations** → rules-prevail preamble, sentences with no outside knowledge and no bracketed number, identity, structure and equality tests, offline mechanics run, switch off by default, Q8 with a criterion. Real-model effect not measurable here.
- **Prompt injection through stored memory** → no free text, two `CHECK` constraints, constant sentences.
- **Cross-subject or cross-student leakage** → unique key and every statement scoped by student and subject; the delete tripwire; tests with two subjects and two students.
- **Concurrency** (P13) → same lock order as the chat; tests in both orders.
- **Creepiness, legal risk of profiling** → explicit, optional, closed, visible, editable, deletable, never inferred, removed at unenrolment; R-D10 still blocks real students; the policy text is kept at `2026-10-v1` provisionally, so students who accepted it never saw the new wording (debt row: raise the version before real use).
- **A restore resurrects deleted preferences** → TD-085 and the operations guide.
- **An in-flight turn uses old preferences** → documented; sent data is not recalled.
- **More code in the chat read phase** → one indexed read before the existing `rollback()`; none when the switch is off.
- **A teacher's unenrolment now deletes student rows** → intended (Q5); logged by identifiers only; covered by the single-delete-path test; it makes the migration a precondition of the deploy (P6, Q12).
- **The deletion tripwire is best effort** → it does not see built SQL (as TD-085 (a)); a debt line says so.
- **No rate limit** on `PUT` and the deletions → bounded by one row per student and subject (Q14).
- **No code guard enforces "fictitious data only"** → the switch off by default, the policy and the debt rows are the controls.

## Migration Plan

Planned only (design approved by Q10; nothing executed). `0011` adds the table with its constraints and indexes; its downgrade drops only that table (the preferences are lost; the table holds nothing else). The migration and the grants (`db-migrate`, then a clean `db-verify`) come **first, always**, before this code takes traffic, switch on or off (P6): unlike a code-only feature, the removal of an enrolment needs the table. Reverting the code needs no data step. Nothing runs against a persistent database in this change; any such step needs its own authorisation and a verified backup.

## Open Questions

Q2, Q7, Q8, Q9 and Q11 to Q14 above. None changes the backend schema or contract already approved; Q11 changes the second Pull Request, Q12 and Q13 change the operations guide and possibly one statement, and Q2 and Q9 change the sentences and the tests that check them.
