# Tasks

> Planned and implemented 2026-12-10. D-E1 (option A) and D-E3 approved by the owner. No Gemini, no real data, no change under `backend/app` or `frontend/src`. Published through pull request #73 (merged as `a71916d`).

## 0. Branch and decisions

- [x] 0.1 Step 0: work on `feature/main-flow-e2e` from `main`; merge only through a pull request
- [x] 0.2 The owner decides D-E1 and D-E3 and approves the artifacts; `openspec validate main-flow-e2e --strict`

## 1. Gate rules first (tests first)

- [x] 1.1 Failing tests in `test_ci_workflow.py`: the step `browser-flow` in order before `summary`, the two reports with their minimums, own credentials per process, ports and local env files checked first, no provider key, the other steps and minimums unchanged; failing runs recorded
- [x] 1.2 Failing tests of the test-only entry point (D-E1): refuses outside `APP_ENV=test`, starts the production factory, the stub cites only from retrieved context; failing run recorded

## 2. The flow

- [x] 2.1 `main-flow.real-backend.spec.ts` with the assertions of D-E2 and the denied student. DEVIATION: no failing run of the spec before the stack existed was recorded; compensated by the mutation checks (2.5)
- [x] 2.2 Test-only entry point and the gate step (API, worker, CLI teacher, web server; own ports; refuses taken ports; stops everything)
- [x] 2.3 Local runs on disposable containers until green
- [x] 2.4 Step `browser-flow` in `privilege_gate.sh` and in the job `privileges`; `real-backend.spec.ts` after the flow (D-E3)
- [x] 2.5 Mutation checks, all fail the run (`reports/2026-12-10-mutation-checks.md`)

## 3. Verification (mandatory steps)

- [x] 3.1 Step N: review and update the unit tests affected by the gate and workflow
- [x] 3.2 Step N+1: unit and integration suites, database state of the disposable cluster (`reports/2026-12-10-step-N+1-unit-test-and-db-verification.md`)
- [x] 3.3 Step N+2: curl endpoint testing not applicable (no endpoint added or changed), stated in the same report
- [x] 3.4 Step N+3: Playwright CLI walk of the flow on the disposable stack with a screenshot, plus the committed suite (`reports/2026-12-10-step-N+3-e2e-verification.md`)
- [x] 3.5 Step N+4: `docs/development_guide.md`, `docs/technical-debt.md` (TD-041 rewritten, TD-020 note)
- [x] 3.6 Independent adversarial review; its Majors fixed and re-reviewed (`reports/2026-12-10-adversarial-review.md`)
- [x] 3.7 Final MUST gates after the last change; five consecutive green runs of the job `privileges` on GitHub (`reports/2026-12-10-final-verification-and-ci-stability.md`: five on pull request #73 and one on `main`)

## Workflow follow-up

- Archive with `/opsx:archive` after the review; both spec deltas are synced then.
