## 0. Branch (MANDATORY)

- [x] 0.1 Work on `feature/student-learning-progress` from `main` (planning artifacts were written in worktree `AsistenteIA-slp-wt` on that branch)

## 1. Owner decision

- [x] 1.1 Owner approved D1, D2, D3, D5, D6, D7, D9 and D10 with the recommended options, and the overview inside this change, on 2026-12-15
- [x] 1.2 Recorded the approved authorisation (2026-12-15) in `docs/base-standards.md` section 8, `openspec/config.yaml` and `docs/roadmap.md` with the wording of D10, R-D10, TD-104 and TD-106 left open
- [x] 1.3 D7 is approved: the owner reviews the new privacy wording before it is written in the frontend (the owner ratified the functional approval of the wording of `2026-12-v2` on 2026-12-16; it is not a legal opinion, TD-064 and R-D10 stay open)

## 2. Backend (no migration: D1; `alembic check` must still report no drift)

- [x] 2.1 Failing tests of the pure module: cumulative-after-each-attempt (repeated and corrected question, one question once), last point equals the cumulative figure of `practice-assessment`, neutral difference only with at least 3 attempts, coverage rules (edited, unpublished, deleted question, no published question), whole percentage rounding, empty series
- [x] 2.2 Failing tests of the routes: the four switches and `404`, roles (`403`, `403`, `401`), enrolment, another student's attempts excluded, foreign and malformed identifiers with the same `404`, withdrawn consent still reads, pagination limits and `422` on out-of-range values, nothing created or changed by a read, question edited or deleted afterwards leaves the series unchanged, no figure or text in captured logs, a constant number of statements for 1 and 50 attempts
- [x] 2.3 Setting `LEARNING_PROGRESS_ENABLED` traced to every list of settings, `.env.example` files, compose, CI and the gate scripts; dependency that requires all four switches
- [x] 2.4 Pure module, reading methods of the attempt repository (scoped by student in the query), service, schemas with fixed fields (no free text, no level or recommendation field), routes; routes registered as role-bound and least-privilege scenarios of the privilege gate; no new grant
- [x] 2.5 D7 approved: policy version `2026-12-v2` in backend settings and the frontend constant, with the tests that fail on drift
- [x] 2.6 Worst-case measurement of D9 (50 attempts of 100 answers, many documents and subjects) with a proof that the seed is what was measured; record the result, and stop and report if it is not acceptable
- [x] 2.7 Mutation checks: remove the student filter, the enrolment check, the revision rule of the coverage and the minimum of 3 attempts in turn and show a test fails each time

## 3. Frontend

- [x] 3.1 Failing component tests: evolution chart and equivalent table, session and cumulative labelled apart, notice of too few attempts, neutral difference with positive, zero and negative values, coverage "n of m" and the empty cases, overview list and empty state, error without stale figures, frontend switch off leaves no entry, route or request
- [x] 3.2 Service, hooks, chart and table components, strings in `strings.es.ts`, entry points from the saved-practice page and the account area; inline SVG with no new dependency (a library needs its own approval); the `dataviz` skill applied, colour never the only carrier
- [x] 3.3 D7 approved: the new privacy wording and the re-acceptance flow (same ratification of 2026-12-16; the re-acceptance flow was seen in the browser run of task 7.1)
- [x] 3.4 Committed Playwright test of the evolution, coverage and overview at 320 px with no accessibility violation, using the existing mocked-suite conventions (and a request guard that fails on any unexpected call)

## 4. Review and update existing tests (MANDATORY)

- [x] 4.1 Update the tests that assume the list of routes, settings, switches, the policy version, the privilege scenarios and the requests allowed in the practice pages

## 5. Run unit and integration tests and verify database state (MANDATORY - AGENT MUST EXECUTE)

- [x] 5.1 Disposable database: baseline, targeted and full suites, state after (no row created by the new routes), report `reports/YYYY-MM-DD-step-5-unit-test-and-db-verification.md`

## 6. Manual endpoint testing with curl (MANDATORY - AGENT MUST EXECUTE)

- [x] 6.1 Disposable stack with the fake model: both routes with their negative cases (switches, roles, enrolment, foreign and malformed identifiers, pagination), data removed afterwards, report in `reports/`

## 7. E2E verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 7.1 Browser run on the real backend of the three views at 320 px (Playwright library script if the MCP would write into the owner's folder, saying so in the report) and the committed suite; environment cleaned; report in `reports/` (2026-12-16: 17 checks passed on a disposable stack, `reports/2026-12-16-real-backend-browser-run.mjs` and `.txt`; the mocked suite is the committed one)

## 8. Documentation (MANDATORY)

- [x] 8.1 `docs/api-spec.yml` and generated types, `docs/development_guide.md` (switch and measurements), `docs/technical-debt.md` (limits of the figures: unvalidated thresholds, doubtful question quality, dependence on stored attempts; TD-104 and TD-106 stay open), standards text of D10; `docs/data-model.md` unchanged and said so
- [x] 8.2 `docs/lessons-learned.md` if the review or the measurements show a lesson; `prompts.md` only with the owner's approval (approved on 2026-12-16 and written in the closing pull request, section 26)

## 9. Final verification

- [x] 9.1 All MUST gates of `docs/base-standards.md` section 9 after the last change (ruff check without cache, ruff format, mypy strict, unit, integration, privilege gate, `alembic check`, frontend tests, lint, build, Playwright) (`alembic check` was not run locally because there is no model or migration change; the CI step that runs it was green on the pull request and on `main`)
- [x] 9.2 Independent adversarial review by a separate subagent (personal data and authorization): findings, fixes and verdict recorded in `reports/`; no open blocker or major
- [x] 9.3 Traceability before archive: status codes, limits and fields agree across `docs/api-spec.yml`, this spec, the tests and the code

## Workflow follow-up

- [x] 10.1 Commit, push, pull request #122 and its merge into `main` (`df33655`, 2026-12-16): each was authorised by the owner and executed
- [x] 10.2 Archive of the change, sync of its specification, lessons learned and `prompts.md`, in a closing pull request that is not merged by this session (authorised on 2026-12-16)
- [x] 10.3 Merge of the closing pull request #123 into `main` (merge commit `cff3ddf`, 2026-12-16), authorised by the owner; CI and CodeQL of `main` on `cff3ddf` finished successfully; the worktree `AsistenteIA-slp-wt` was removed afterwards under the same authorisation (HEAD equal to the merged head, clean, no ignored files)
- [x] 10.4 Update of the owner's local environment with this code (no migration is needed, there is none in this change; the switch is read when the containers start) *(done after the archive, each time authorised by the owner and marked on 2026-12-17: on 2026-12-16 the deployment worktree moved to `main` `6b37aee`, which contains the merge `cff3ddf`, with a code-only update script of the owner's `AsistenteIA-local` folder, backup `asistenteia_code_update_20261216T201735Z`; on 2026-12-17 it moved to `da2b7ab`, backup `asistenteia_code_update_20261217T025741Z`. The database stayed at `0018`, the images and containers were not recreated and the switches stayed off. This does not cover 10.5 and 10.6, which stay open.)*
- [ ] 10.5 Activation of `LEARNING_PROGRESS_ENABLED` and `VITE_LEARNING_PROGRESS_ENABLED`: pending, not authorised and not executed; the switches stay off and real students stay blocked by R-D10, TD-003, TD-063 and TD-064
- [ ] 10.6 Validation of the three views by hand on the owner's stack with the demo data, after 10.4 and 10.5: pending (the browser run of task 7.1 used a disposable stack)
