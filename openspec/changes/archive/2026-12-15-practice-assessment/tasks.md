# Tasks

Order of `docs/openspec-tasks-mandatory-steps.md`. Each group: failing tests first, with the failing run recorded.

## 0. Branch (MANDATORY)

- [x] 0.1 Work on `feature/practice-assessment` from `main`

## 1. Owner decision

- [x] 1.1 Record the approved decisions in `docs/base-standards.md` section 8, `openspec/config.yaml` and `docs/roadmap.md`

## 2. Database

- [x] 2.1 Failing tests: constraints, cascades, the identifier of a deleted question (D15), privileges of each role, user-reference list, upgrade and downgrade
- [x] 2.2 Models and migration `0018` with downgrade; privilege matrix; `alembic check` and `db-verify`

## 3. Backend

- [x] 3.1 Failing tests: switches, roles, consent, enrolment, another student, foreign and malformed identifiers, grading, unknown fields, limits, skipped and `409`, duplicate key under concurrency, pagination, figures and thresholds at their limits, deletions with switches off, document, subject and account deletion, concurrency with withdrawal, unenrolment and account deletion, logs
- [x] 3.2 Setting `PRACTICE_HISTORY_ENABLED` traced to every list of settings and routes; revision in the practice payload
- [x] 3.3 Repository, pure figures module, service, routes, rate limit; role-bound and least-privilege scenarios

## 4. Frontend

- [x] 4.1 Failing component tests: save action and notice, no request without saving, skipped and errors, history, detail, figures, comparison rules, deletions with confirmation, keyboard, focus, plain text, switch off
- [x] 4.2 Screens, service, hooks, strings; privacy text and policy version; deletion entry in the account page
- [x] 4.3 Committed Playwright test of save, history, comparison and delete at 320 px with no accessibility violation

## 5. Review and update existing tests (MANDATORY)

- [x] 5.1 Update tests that assume no answer is ever sent, the list of routes, settings, tables and the policy version

## 6. Run unit and integration tests and verify database state (MANDATORY - AGENT MUST EXECUTE)

- [x] 6.1 Disposable database: baseline, targeted and full suites, state after, report `reports/YYYY-MM-DD-step-6-unit-test-and-db-verification.md`

## 7. Manual endpoint testing with curl (MANDATORY - AGENT MUST EXECUTE)

- [x] 7.1 Disposable stack with the fake model: each route with its negative cases, data removed afterwards, report in `reports/`

## 8. E2E verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 8.1 Playwright MCP on the real backend and the committed suite, environment cleaned, report in `reports/` (done with a Playwright library script instead of MCP; alternative accepted by the owner on 2026-12-15)
- [x] 8.2 Owner's condition of 2026-12-15: the student is informed before the oldest attempt is removed (filter `document_id`, warning and button at 50, tests with mutation check)

## 9. Documentation (MANDATORY)

- [x] 9.1 `docs/api-spec.yml` and generated types, `docs/data-model.md`, `docs/development_guide.md`, `docs/technical-debt.md` (retention, backups, self-reported practice, TD-104), `.env.example` files

## 10. Final verification

- [x] 10.1 All MUST gates of `docs/base-standards.md` section 9 after the last change
- [x] 10.2 Independent adversarial review by a separate subagent, and corrections

## Workflow follow-up

- Commit, push, Pull Request, merge, archive, migrating the local database and enabling any switch each need the owner's authorisation.
- Real students need the legal opinion (R-D10), a retention period and the other conditions of the pilot.
