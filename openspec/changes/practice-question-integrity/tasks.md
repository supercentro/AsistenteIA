# Tasks

## 0. Setup

- [x] 0.1 Work on `feature/practice-question-integrity` from `main`

## 1. Fragment integrity (test first)

- [x] 1.1 Failing tests for A1 to A3, including the existing delimiter forms; record the failing run
- [x] 1.2 Implement D1 and D2 in `practice_rules.py`

## 2. Rules on generated items (test first)

- [x] 2.1 Failing tests for A4 to A6, at rules and API level; record the failing run
- [x] 2.2 Implement D3, D4, D5 and the reason counts in the log, without content
- [x] 2.3 Add the two sentences of D6 and their tests (copy check included)
- [x] 2.4 Update the Spanish UI text and its test (D7)

## 3. Verification

- [x] 3.1 Review and update existing tests that expect `(n)` labels or the old text
- [x] 3.2 Run unit and integration tests, verify the database state, write `reports/YYYY-MM-DD-step-N+1-unit-test-and-db-verification.md`
- [x] 3.3 Manual `curl` checks with the fake model on a disposable database, restored afterwards
- [x] 3.4 Browser check (Playwright MCP) and `npm run test:e2e`
- [x] 3.5 Replay both runs (A7) without any model call
- [x] 3.6 Mutation check for each new rule
- [x] 3.7 Independent adversarial review; fix findings

## 4. Documentation

- [x] 4.1 Update the endpoint description in `docs/api-spec.yml` and regenerate the frontend types
- [x] 4.2 Update TD-104 with what is corrected and what remains; keep it open
- [x] 4.3 Run all MUST gates of `docs/base-standards.md` section 9; `openspec validate --strict`

## Workflow follow-up

- Commit, push, Pull Request, merge and archive each need the owner's authorisation.
- A real-model run needs its own plan, budget and authorisation.
