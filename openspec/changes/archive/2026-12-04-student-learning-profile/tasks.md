# Tasks

Report files go in `reports/` with the pattern of `docs/openspec-tasks-mandatory-steps.md`
(`YYYY-MM-DD-step-<n>-<subject>.md`). Only disposable databases and fictitious data are used; the real
model is never called. The owner's decisions of 2026-12-02 and 2026-12-03 are in `design.md` and in
`reports/`. Two Pull Requests, both merged into `main`: PR 1 backend (sections 1 to 7, #49, merge `8ac9a34`), PR 2 frontend
(section 8, #50, merge `ebb11d0`). Every task is done. Task 3.4 was split on 2026-12-04 (owner decision, option 2): its offline part is checked here, and the comparison with a real model moved to the independent change `student-preferences-real-model-evaluation` (planning only, not started). Decision Q8 and TD-087 (d) stay open and keep blocking any use outside development. `prompts.md` and `docs/lessons-learned.md` were updated at the close (2026-12-04).

## 0. Setup: approvals and feature branch (MANDATORY - FIRST STEP)

- [x] 0.1 Record the owner's decisions (Q1, Q3 to Q6, Q10, M1, M3, the `PUT` shape, delete-all, the prompt sentences) in `reports/` and update the artifacts to match them
- [x] 0.2 Independent adversarial review of the corrected planning artifacts; no open Blocker or Major
- [x] 0.3 (partly) The owner answered Q2, Q9 and Q12 to Q14 on 2026-12-03 (see design); **still open**: Q8 (criterion) before any use outside development, Q7, and Q11 before the frontend Pull Request
- [x] 0.4 Create and verify branch `feature/student-learning-profile` from the current `origin/main` (Pull Request 1; a stated deviation: the change has two Pull Requests, the second uses `feature/student-learning-profile-ui` after the first is merged)
- [x] 0.5 With the approval of Q1 and the owner's authorisation of 2026-12-03 (done): edit `docs/base-standards.md` §8 and the context of `openspec/config.yaml` (experimental slice, switched off by default, fictitious data), and record R-D1 (extended to this slice), R-D7 (approved) and R-D10 (deferred for this slice, still blocking real students) in `docs/roadmap.md`
- [x] 0.6 Capture the baseline before any change: snapshot of the messages `build_prompt` returns for fixed inputs on `main`, and the offline evaluation report with the fake model

## 1. Backend: tests first, schema and permissions (Pull Request 1)

- [x] 1.1 Failing tests first (unit and integration against a real PostgreSQL) for every scenario of `student-explanation-preferences`, the `rag-chat` and `account-erasure` deltas: closed options (API and `CHECK`), isolation between students and subjects, denied cases (teacher, anonymous, non-enrolled, unknown subject, identifier in the request), `PUT` answers (200 representation, missing key as null, both null, 404, 403 consent before enrolment), delete one and delete all with the switch off, switch off, retention (unenrolment removes the row, re-enrolment starts empty, withdrawal keeps it), cascade on account and subject deletion, refused commit, and the concurrency matrix of design P13 in both orders with real rows and locks (unenrolment, withdrawal, account deletion, subject deletion, two `PUT`, unenrolment against account deletion, delete-all against `PUT`); record the failing run; add the failure scenarios of the read of the preferences, the model and the vector search
- [x] 1.2 Migration `0011` (table, `CHECK` constraints, unique key, index, foreign keys with `ON DELETE CASCADE`) with a downgrade that drops only the table; upgrade, downgrade and `alembic check` on a disposable database; state in the operations guide that the migration and the grants come first, always (switch on or off), and test that a teacher's unenrolment works after them and answers a documented 500 without the table (Q12)
- [x] 1.3 Privilege matrix: API role only (`SELECT`, `INSERT` of the columns the code sets, `UPDATE` of the choices and `updated_at`, `DELETE`), worker and CLI nothing; **spike first**: prove that the privilege inventory sees `insert(...).from_select(...).on_conflict_do_update(...)` and the `delete` statements, otherwise adapt the statement; `db-verify`, inventory, matrix and role-bound tests pass; a role-bound scenario for each new route
- [x] 1.4 Update the registries and guards: `tests/integration/test_user_references.py` (`student_id` with `CASCADE` and a new sibling check for `subject_id`), `test_least_privilege_coverage.py`, `test_endpoint_commits.py`, `test_fetched_value_columns.py`, `test_api_contract.py`, `tests/unit/test_commit_failure_responses.py`, `test_worker_settings.py`, and a best-effort syntax-tree test that every `delete(StudentSubjectPreference)` carries a `student_id` predicate (allowed in `enrollment_repository.py` and the preferences repository), with its mutation check

## 2. Backend: implementation (Pull Request 1)

- [x] 2.1 Model, repository, service and routes with the switch (role, then 404 for read and replace only), the check order of design P4, the lock order of design P13 for `PUT` (advisory lock of student and subject, shared lock of the user row, consent, enrolment, upsert), explicit commit before responding, documented 401, 403, 404, 422, 500 and 503, identifiers-only logging; tests of 1.1 pass
- [x] 2.2 Unenrolment: delete the student's preference row of that subject inside `EnrollmentRepository.delete_for_teacher_subject`, after its advisory lock, inside its savepoint and only when the enrolment was deleted; if the unenrolment-against-account-deletion test finds a deadlock, take the user row `FOR KEY SHARE` first; `test_enrollment_single_delete_path.py` and the unenrolment tests still pass
- [x] 2.3 Setting `STUDENT_PREFERENCES_ENABLED` (default `false`, validated, in `backend/.env.example`)
- [x] 2.4 Prompt: pure mapping from values to the constant sentences of design P2, optional argument of `build_prompt`, read of the row in the read phase before its `rollback()` (nothing queried when the switch is off), values carried in `RetrievedContext`; retrieval, history, storage and the no-material path unchanged; tests of 1.1 pass
- [x] 2.5 Update `docs/api-spec.yml` (four operations, the schema, errors) and `docs/data-model.md` (table, privileges, deletion rules); check the generated frontend types and a real server with the production arguments

## 3. Regression controls for answers and citations (Pull Request 1)

- [x] 3.1 Identity test: with no preferences or the switch off, the messages sent to the model equal the snapshot of task 0.6; a mutation that leaves the paragraph in must fail it
- [x] 3.2 Structure tests per value and per pair, and the sentence properties: unchanged grounding text first, constant sentences only, outside `<CONTEXT>`, no sentence asks for outside knowledge, none contains text that the citation pattern reads as a marker, the sentence table equals an exact snapshot, a value outside the set is ignored (with a fake repository or a disposable database without the `CHECK`)
- [x] 3.3 Equality tests with and without preferences: text embedded, chunks retrieved, `select_cited`, stored sources and messages, response body, one model call per turn, no model call without material
- [x] 3.4 (split on 2026-12-04; only the offline part is checked, see `reports/2026-12-04-closure-assessment.md`) Offline evaluation with the fake model: the run with nothing stored equals task 0.6; runs with a forced preference exercise the mechanics (repeated on the merged code `ebb11d0`: three runs identical to the run before the feature, no problems). The fake model ignores its prompt, so the real-model effect was **not measured**. The comparison with a real model on fictitious data with the criterion of design P10.5 is **not part of this change**: it moved to `student-preferences-real-model-evaluation`

## 4. Review and Update Existing Unit Tests, Pull Request 1 (MANDATORY)

- [x] 4.1 Review and update the existing tests that list migrations, tables, privileges, routes, settings, deletions or what an account deletion or an unenrolment removes (migration head, privilege matrix and inventory, role-bound coverage, commit-failure classification, worker settings, prompt builder, RAG service, account deletion, unenrolment, single delete path)

## 5. Run Unit Tests and Verify Database State, Pull Request 1 (MANDATORY)

- [x] 5.1 Capture the database baseline on a disposable cluster, run targeted then full unit, integration and privilege suites, verify the state afterwards, run `ruff` and `mypy --strict` (in the test container if the host blocks it) and write the report

## 6. Manual Endpoint Testing with curl, Pull Request 1 (MANDATORY - AGENT MUST EXECUTE)

- [x] 6.1 Real server with the production arguments on a disposable database with fictitious accounts: every route, the denied cases, the switch on and off (deletion with it off), unenrolment removing the row, the effect on the chat prompt with the fake model, logs without values; restore the state and write the report

## 7. Documentation and close of Pull Request 1 (MANDATORY)

- [x] 7.1 (done except `prompts.md`, which is not touched) Update `docs/development_guide.md` (switch, migration and grants order, restore), `docs/backend-standards.md` §6 and §10 (stored preferences and the prompt-injection rules; only with the owner's approval of that standard), `docs/technical-debt.md`, `docs/roadmap.md`, and `prompts.md` only if the owner approves. Debt rows to add or extend: the policy version kept at `2026-10-v1` (raise it before real use), backups and restore bringing preferences back (TD-085), turns in flight that used old preferences, the real-model effect not measured, the migration being a precondition of the deploy because of the unenrolment cleanup (Q12), rows that survive a restore or a rollback and could be applied again on re-enrolment (Q13), the best-effort deletion tripwire, no rate limit (Q14), R-D10 still blocking real students
- [x] 7.2 Independent adversarial review of the code with a privacy and prompt-injection focus; no open Blocker or Major
- [x] 7.3 All MUST gates of `docs/base-standards.md` §9 after the last change; `openspec validate --all` passes

## 8. Frontend (Pull Request 2, after Pull Request 1 is merged)

- [x] 8.1 Create and verify branch `feature/student-learning-profile-ui` from the current `origin/main`
- [x] 8.2 Failing component tests first for every scenario of `frontend-explanation-preferences` and of the `frontend-account-privacy` delta (switch, load, save with the notice, remove, cancel, 404 as "not enrolled", 403, 401, 500, 503, no answer, late answer after another sign-in, nothing in browser storage, the question request unchanged, held student, the action of the account page with and without the switch per Q11); record the failing run
- [x] 8.3 Service, hooks, panel in the chat page with the notice next to the save action, account action, switch `VITE_STUDENT_PREFERENCES_ENABLED`, regenerated types; tests of 8.2 pass
- [x] 8.4 (the owner approved the copy and the notices functionally on 2026-12-03, provided they match the implemented behaviour) Spanish copy and the policy draft lines (what is stored, what Gemini receives, who sees it, removal at unenrolment, how to delete), approved by the owner
- [x] 8.5 Review and update existing frontend tests; run lint, types, format, unit tests with coverage, build and `check:api-types`
- [x] 8.6 Playwright Test specification (keyboard, 320 px, accessibility scan) and Playwright MCP run on a disposable stack; real-server `curl` of the body shapes; reports
- [x] 8.7 (verdict FAIL before the fixes; both Majors closed, see the report) Independent adversarial review; no open Blocker or Major
- [x] 8.8 (done on 2026-12-03 with the owner's authorisation of `docs/frontend-standards.md` and `docs/roadmap.md`) Update docs and the roadmap; all MUST gates of §9; `openspec validate --all` passes

## Workflow follow-up

- The real-model comparison (decision Q8, TD-087 (d)) is planned in the change `student-preferences-real-model-evaluation` and needs the owner's decisions E1 to E5 before any real call.
- Applying `0011` and the grants to any persistent database needs its own authorisation and a verified backup.
- Real students stay blocked by the R-D10 opinion, TD-003, TD-063 and TD-064; this change does not lift them.
- `personalised-study-support` (use of the profile in suggestions) is a separate change and needs its own exploration.
