> Planned on 2026-12-18 after the owner approved option E1 (eligibility granted only by the operator). **Implemented on 2026-12-18** after the owner authorised the implementation, the commit, the push and the pull request (no merge, no archive, no activation, no migration of the persistent database). Open at that point: 5.2 and 5.5 (the status of TD-071 after the review), 6.1 (the independent review, which needs a separate session) and 6.2 (final gates and CI). Follows `docs/openspec-tasks-mandatory-steps.md`. No Gemini call; every switch stays off; fictitious data only; TD-071 does not change status before task 6.1.

## 0. Branch

- [x] 0.1 Step 0: branch `feature/activity-student-eligibility` from `main` (planning branch created from `8778d9b` in worktree `AsistenteIA-ase-wt`; the apply session verifies it is up to date with `main`). Merge only through a Pull Request. Verify: `git branch --show-current` and `git merge-base --is-ancestor origin/main HEAD`.

## 1. Owner decisions before implementation (the agent cannot do these)

- [x] 1.1 *(Done 2026-12-18: D1 approved by the owner; the CLI as the only way to grant is part of the approval of E1 of the same day.)* The owner approves the separate table `student_metrics_eligibility` instead of the column `users.metrics_eligible_at` (design D1, the guard of `users` stays intact), the new storage (R-D7) and the operator CLI as the only way to grant (D3). Verify: the approval is recorded in `design.md` and the proposal.
- [x] 1.2 *(Done 2026-12-18: the owner approved D5 and D6 as written.)* The owner confirms or changes D5 (the enrolled count is eligible-only) and D6 (counting starts at the approval). If D6 changes, update the spec requirement "Counting starts at the approval" and tasks 2.5 and 3.6 first (`/opsx:update`).
- [x] 1.3 *(Done 2026-12-18: the owner decided to keep every standard intact, `docs/base-standards.md` and `docs/backend-standards.md` included, and to document the eligibility rules only in OpenSpec: this change's specification and design, and, once archived, the main spec `metrics-student-eligibility`.)* Decision recorded: no standard is edited by this change. Verify: no file of `docs/` named `*-standards.md` appears in the diff of the implementation pull request.

## 2. Tests first (backend)

- [x] 2.1 Unit tests of the eligibility condition: the compiled statements of `ActivityRepository._scoped`, `SignalRepository._scoped` and `ActivityRepository.enrolled_count` reference the eligibility table, and the student-owned reads (`MessageRepository.citation_details`, practice, preferences) do not. [tests/unit]
- [x] 2.2 Unit tests of the commands `approve-student` and `revoke-student`: one email, batch from standard input (one per line, at most 500, blank lines and duplicates, all or nothing, line numbers of refused lines), uniform refusal for unknown, teacher and administrator, idempotent repeat, and no email, password or hash in the output, the operator log line or the exception text. [tests/unit]
- [x] 2.3 Integration tests of the commands with the CLI database role on the test database: approve, revoke, repeat, refusal leaves no row, one `operator_audit_events` row per change with the operation `eligibility_add` or `eligibility_del`, the student id and role and no email, and the guard of `users` still refuses the CLI role any change of a student row. [tests/integration]
- [x] 2.4 Privilege tests: the application role can SELECT and cannot INSERT, UPDATE or DELETE the table; the CLI role can SELECT, INSERT and DELETE and nothing else; every other role has nothing; `db-verify` reports no difference; the privilege inventory and `tests/privilege_matrix_check.py` include the table. [tests, `privileges` CI job]
- [x] 2.5 Integration tests of the reads through the real routes and SQL (switch on for the test only, fictitious data): a class padded with four non-eligible controlled accounts and one eligible real student shows every figure withheld; five or more eligible students show the figures; the enrolled and active counts and the minimum group count eligible students only; the topic ranking and the learning signals ignore non-eligible students; messages before the approval do not count and approving a student does not change a week that had already ended; a revocation removes the student from every week and a later approval restarts from its own time; another teacher, a student and an anonymous caller get the same refusals as before. [tests/integration]
- [x] 2.6 Tests that nothing exposes the eligibility: no route and no field of `docs/api-spec.yml` or of the OpenAPI document mentions it, and no response of the student, teacher or administrator routes carries it; deleting the account removes the row and the next aggregate no longer counts the student; `tests/integration/test_user_references.py` states the rule of the new reference. [tests/integration, tests/unit]
- [x] 2.7 Run the new tests before any implementation and record the failing run (command and failure summary) in `reports/`. Verify: the report file exists and lists the failing tests.

## 3. Implementation (backend only)

- [x] 3.1 Migration `0019`: table `student_metrics_eligibility` (`student_id` primary key and foreign key to `users(id)` with `ON DELETE CASCADE`, `approved_at` default `clock_timestamp()`), widen `operation_known` of `operator_audit_events` with the two new operations; working `downgrade`; model in `app/models/`. Verify: the migration runs on a clean database, `alembic check` reports no drift, and the upgrade and downgrade are exercised.
- [x] 3.2 Privilege matrix and verification: `app/db_privileges.py` (known columns and grants of every role), `app/db_admin/guards.py` (audit function and trigger of the new table for the CLI role), `db-grants` and `db-verify`. Verify: tasks 2.3 and 2.4 pass.
- [x] 3.3 The eligibility condition in one module of `app/repositories/` and its application in `ActivityRepository._scoped`, `SignalRepository._scoped` and `ActivityRepository.enrolled_count` (the topic ranking inherits it). Verify: tasks 2.1 and 2.5 pass.
- [x] 3.4 The commands `approve-student` and `revoke-student` in `app/cli.py` with the operator log line and the batch form from standard input. Verify: tasks 2.2 and 2.3 pass.
- [x] 3.5 The reference rule of the new table in `tests/integration/test_user_references.py` and in `docs/data-model.md`. Verify: task 2.6 passes.
- [x] 3.6 Counting starts at the approval (design D6): a message counts only when it is not earlier than the approval time of its student, in the three sites. Verify: the two scenarios of the requirement pass in task 2.5.

## 4. F8 evidence and mutation checks

- [x] 4.1 Turn the two confirmation tests of `tests/integration/test_activity_inference_f8.py` into the mitigated expectation and add one test of the residual: when the operator approves the four controlled accounts the figures reappear (a pass means the condition is open and it is recorded in TD-071). Verify: the file passes and its header says which expectation changed.
- [x] 4.2 Remove the `xfail(strict=True)` of `test_v2_property_holds_the_real_students_activity_is_not_recoverable` in `tests/unit/test_activity_inference_vectors.py` once it passes with the condition, and leave the `xfail` of V3 untouched. Verify: the strict marker did not fail the run and V3 still fails as expected.
- [x] 4.3 Mutation checks, each shown to fail a named test and then reverted: remove the condition at each of the three sites; remove the start at the approval; remove the cascade; give the application role INSERT on the table; let the guard of `users` accept a student change. [record in `reports/`]

## 5. Mandatory steps

- [x] 5.1 Step N: review and update the existing tests that enrol students and expect figures (activity, topics, signals, support helpers): they approve their fictitious students first. Verify: no test relies on a student being counted without approval.
- [x] 5.2 Step N+1: run the unit and integration suites and the privilege job, verify the database state before and after, and save `reports/YYYY-MM-DD-step-5-2-unit-test-and-db-verification.md`.
- [x] 5.3 Step N+2: manual run by the agent on a disposable stack with fictitious data: the two commands (single, batch, refusals, repeat), then the padded scenario through the real API with the switch on for the check only (`curl` on `GET /subjects/{subject_id}/activity`, the ranking and the signals) before and after the approvals; the check leaves no data behind and the report is saved in `reports/`.
- [x] 5.4 Step N+3: record that the change has no user-facing flow and no browser run is needed (the dashboards and recommendations are unchanged), and that no behaviour depends on server transport, so `TestClient` and the manual run are sufficient. Verify: the statement is in the report of 5.3.
- [ ] 5.5 Step N+4: update `docs/data-model.md` (table, matrix, operations of the audit), `docs/development_guide.md` (the commands, how to approve test accounts, the upgrade window `0019`), `docs/technical-debt.md` (TD-071 status after 6.1, notes in TD-069 and TD-100, a row for the residuals of this change), `docs/roadmap.md` (task 3.3 of `activity-privacy-hardening` carried here) and check `docs/api-spec.yml` for divergence (none expected). No standard is edited (decision 1.3); `readme.md` and `prompts.md` only with the owner's approval.

## 6. Review and gates

- [ ] 6.1 Independent adversarial review (authorization and personal data) by a separate session: can a teacher, a student or an administrator obtain or change the eligibility; does any figure, count or error still leak the population of non-eligible accounts; does the audit or the log keep an email; does the downgrade or a rollback of the code reopen F8; report with findings, fixes and verdict, no open blocker or major. Only then does TD-071 change status (never to "closed" or "accepted").
- [ ] 6.2 Final verification of the MUST gates of `docs/base-standards.md` section 9, re-run after the last change: `ruff check --no-cache`, `ruff format --check`, `mypy --strict`, backend unit and integration suites, the `privileges` job, `alembic check`, `openspec validate --all --strict`, and the CI jobs of the pull request.

## 7. Alignment with the unarchived metric changes

- [x] 7.1 Align the wording of the three unarchived delta specs that count enrolled students (`activity-events-and-metrics`, `frequent-questions-and-topics`, `learning-difficulty-signals`) with "enrolled and eligible" using `/opsx:update`, without changing their tasks or status. Verify: `openspec validate --all --strict` passes and each delta refers to `metrics-student-eligibility`.

## Workflow follow-up

- Open the pull request against `main`; merge only with the owner's authorisation.
- The upgrade of the owner's local database to `0019` (like the windows of `0016` to `0018`) and any update of the local stack are separate authorisations; until then the stack keeps running the code at `da2b7ab` and the switches stay off.
- After the merge and the review, the five activity changes and this one are archived together in dependency order (`activity-events-and-metrics`, `teacher-activity-dashboard`, `activity-privacy-hardening`, `frequent-questions-and-topics`, `learning-difficulty-signals`, then this one), comparing each synced specification with the code first. The archive stays blocked while any Major finding that §9.8 covers is open; TD-072, TD-069 and its variants need the owner's decision.
- Enabling any of the capabilities with real students stays NO-GO: R-D10, TD-003, TD-063, TD-064, TD-072 and the legal evaluation are open.
- Invitation-only registration (E3) and a second source of eligibility are a later change.
