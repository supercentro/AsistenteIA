# Tasks

## 0. Branch (MANDATORY)

- [x] 0.1 Work on `feature/adaptive-learning-recommendations` from `main` (the planning artifacts were written in worktree `AsistenteIA-alr-wt` on that branch; implementation starts only with the owner's authorisation)

## 1. Owner decision

- [x] 1.1 The owner approved D1 to D10 of `design.md` on 2026-12-16 with the recommended options, without generative AI and without new persistence (options: A deterministic on the server, no table, fifth switch, four rules with the cap of 5, per subject, counts only, nothing without saved practice, link without pages, policy `2026-12-v3`, standards text)
- [x] 1.2 Recorded the approved authorisation (2026-12-16) in `docs/base-standards.md` section 8, `openspec/config.yaml` and `docs/roadmap.md`, with TD-104, TD-106, TD-110 and R-D10 left open; implementation stays unauthorised
- [x] 1.3 D9: the owner approved the policy version `2026-12-v3` on 2026-12-16 and, on 2026-12-16, expressly approved the exact wording of its two paragraphs (a functional approval, not a legal opinion), which is the wording written in the frontend

## 2. Backend (no migration: D2; `alembic check` must still report no drift)

- [x] 2.1 Failing tests of the pure module: the four kinds, the thresholds shared with `practice-assessment` (3 questions, half wrong, latest answer counts, a corrected question counts as right), `few`, revision-aware `continue` and `start`, no recommendation of a document without published questions, the fixed order and ties, the cap of 5 with the total, same data same list
- [x] 2.2 Failing tests of the route: the five switches and `404`, roles (`403`, `401`), enrolment, another student's attempts excluded, foreign and malformed identifiers with the same `404`, withdrawn consent still reads, empty list with no saved attempt, no field naming a level, rank or advice, no log line with a figure or title, no row created, no provider call
- [x] 2.3 Setting `ADAPTIVE_RECOMMENDATIONS_ENABLED` traced to every list of settings, `.env.example` files, compose, CI and the gate scripts; dependency that requires all five switches
- [x] 2.4 Pure module (reusing the cumulative function), bulk reading methods on the attempt repository scoped by student and subject in the query, service, schemas with fixed fields, route registered as role-bound and in the privilege matrix with the proof that worker and command-line roles read nothing
- [x] 2.5 D9 approved: policy version `2026-12-v3` in backend settings and the frontend constant, with the tests that fail on drift
- [x] 2.6 Worst-case measurement of D12 (50 attempts of 100 answers, many documents and topics, a million answers behind it) with a proof that the seed is what was measured; record the result, and stop and report if it is not acceptable (no index is added silently)
- [x] 2.7 Mutation checks: remove the student filter, the enrolment check, the revision rule, the minimum of 3 questions, the "no saved practice" rule and the cap in turn and show a test fails each time
- [x] 2.8 Failing tests of D13: a withdrawn topic beside a published one (draft and deleted), a topic withdrawn in part, a question published again, no stored row changed and the history still showing the answers; record the failing run
- [x] 2.9 Count only published questions in the reading used for `reinforce` and `look` (D13), with a mutation check of the condition recorded with its output, and the worst-case measurement of D12 again

## 3. Frontend

- [x] 3.1 Failing component tests: the panel with each kind and its figures in words, the notice of too few answers, the notice of what the list is not, the empty state without saved practice, loading and error states, links to the practice page of the document, no label of level, switch off means no panel and no request
- [x] 3.2 Service, hook, panel component and strings in `strings.es.ts`, placed in the saved-practice page of the subject; no new dependency
- [x] 3.3 D9 approved: the new privacy wording and the re-acceptance flow
- [x] 3.4 Committed Playwright test of the panel at 320 px with no accessibility violation, with the existing mocked-suite conventions and a request guard that fails on any unexpected call
- [x] 3.5 Say in the rule texts of `reinforce` and `look` that only published questions count, test first

## 4. Review and update existing tests (MANDATORY)

- [x] 4.1 Update the tests that assume the list of routes, settings, switches, the policy version (about 28 files name it), the privilege scenarios and the requests allowed in the practice pages

## 5. Run unit and integration tests and verify database state (MANDATORY - AGENT MUST EXECUTE)

- [x] 5.1 Disposable database: baseline, targeted and full suites, state after (no row created by the new route), report `reports/YYYY-MM-DD-step-5-unit-test-and-db-verification.md`

## 6. Manual endpoint testing with curl (MANDATORY - AGENT MUST EXECUTE)

- [x] 6.1 Disposable stack with the fake model: the route with its negative cases (switches, roles, enrolment, foreign and malformed identifiers, empty history, more than 5 items), data removed afterwards, report in `reports/`

## 7. E2E verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 7.1 Browser run on the real backend of the panel at 320 px (Playwright library script if the MCP would write into the owner's folder, saying so in the report) and the committed suite; run before the merge, not deferred; environment cleaned; report in `reports/`

## 8. Documentation (MANDATORY)

- [x] 8.1 `docs/api-spec.yml` and generated types, `docs/development_guide.md` (switch and measurements), `docs/technical-debt.md` (new entry: unvalidated thresholds, doubtful question quality, dependence on stored attempts, the order read as a ranking, no legal review; linked to TD-104, TD-106 and TD-110, which stay open), `docs/roadmap.md`, `docs/data-model.md` only if it lists switches or privileges
- [x] 8.2 `docs/lessons-learned.md` if the review or the measurements show a lesson; `prompts.md` only with the owner's approval
- [x] 8.3 `docs/api-spec.yml` (and generated types) and TD-111 state the published-question condition

## 9. Final verification

- [x] 9.1 All MUST gates of `docs/base-standards.md` section 9 after the last change (ruff check without cache, ruff format, mypy strict, unit, integration, privilege gate, `alembic check`, frontend tests, lint, build, Playwright)
- [x] 9.2 Independent adversarial review by a separate subagent (personal data and authorization): findings, fixes and verdict recorded in `reports/`; no open blocker or major (reopened on 2026-12-16 for an incomplete fix and closed again with `reports/2026-12-16-closing-review.md`: no open blocker or major)
- [x] 9.3 Traceability before archive: status codes, limits and fields agree across `docs/api-spec.yml`, this spec, the tests and the code (reopened on 2026-12-16 for finding F2 and closed again after the fix; see `reports/2026-12-16-withdrawn-questions-review.md`)

## 10. Workflow follow-up

- [x] 10.1 Commit, push and pull request, each only with the owner's authorisation; merge only with the owner's authorisation (PR #125 planning, PR #126 implementation, both merged)
- [x] 10.2 Archive, sync of the specification, lessons learned and `prompts.md`, in a closing pull request, with the owner's authorisation

Activating the feature is not part of this change: the former tasks 10.3 (local environment and fifth switch) and 10.4 (validation by hand) were moved on 2026-12-16, with the owner's approval, to the activation conditions of TD-111 in `docs/technical-debt.md`.
