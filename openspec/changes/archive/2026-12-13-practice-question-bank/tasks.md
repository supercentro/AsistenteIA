# Tasks

Tests come first in every group; record the failing run in the report (`docs/base-standards.md` §9.2). No real Gemini call.

## 0. Setup

- [x] 0.1 Work on branch `feature/practice-question-bank` from `main` and verify with `git branch --show-current`

## 1. Data

- [x] 1.1 Write failing migration and constraint tests (tables, checks, cascades from document and chunk, topic snapshot, `purpose` default and check, round trip keeping the other data)
- [x] 1.2 Add models and migration `0017` with downgrade; verify upgrade, downgrade, upgrade and `alembic check`
- [x] 1.3 Extend the privilege matrix and its tests; verify the privilege gate (API role only)
- [x] 1.4 Update `docs/data-model.md`; verify names and limits match the migration

## 2. Generation service

- [x] 2.1 Write failing unit tests for item validation, fragment selection and prompt building (neutralised delimiters, no titles)
- [x] 2.2 Implement the parser, the selection and the prompt; verify 2.1 passes
- [x] 2.3 Write failing tests for generation: success, partial, nothing usable, timeout, blocked, limits before the call, document deleted during the call, no open transaction during the call
- [x] 2.4 Implement repository and service (ownership inside the queries, re-check before insert); verify 2.3 passes
- [x] 2.5 Record the metering purpose and split the report by it; verify with failing-first unit tests
- [x] 2.6 Return a valid array from `FakeLLMService` for the practice prompt; verify the chat tests are unchanged

## 3. API

- [x] 3.1 Write failing integration tests for every scenario of the spec, with the denied cases (switch off, student, anonymous, other teacher, mixed identifiers, stale revision, rate limit) and extreme inputs
- [x] 3.2 Implement schemas, endpoints, settings (`PRACTICE_QUESTIONS_ENABLED`, `PRACTICE_GENERATION_RATE_LIMIT`) and `.env.example`; verify 3.1 passes
- [x] 3.3 Update `docs/api-spec.yml`, regenerate the frontend types and verify `npm run check:api-types` or the CI equivalent is clean

## 4. Teacher page

- [x] 4.1 Write failing component tests: generate, review, edit, publish, delete, errors, switch off, output shown as plain text
- [x] 4.2 Implement service, hooks, page and route behind `VITE_PRACTICE_QUESTIONS_ENABLED`, with Spanish strings in the single strings file and a fictitious-data notice; verify 4.1 passes
- [x] 4.3 Add a Playwright test of generate, edit and publish with the fake model

## 5. Verification

- [x] 5.1 (MANDATORY) Review and update existing unit tests affected by the change
- [x] 5.2 (MANDATORY) Run unit and integration tests with database state before and after; write `openspec/changes/practice-question-bank/reports/YYYY-MM-DD-unit-tests.md`
- [x] 5.3 (MANDATORY, AGENT MUST EXECUTE) Exercise every new route with curl against a real Uvicorn on a disposable database with the fake model, restore its state, and record it
- [x] 5.4 (MANDATORY, AGENT MUST EXECUTE) Verify the page with Playwright MCP and run Playwright Test
- [x] 5.5 (MANDATORY) Update `docs/development_guide.md`, `docs/backend-standards.md` if needed, and register residual risks in `docs/technical-debt.md`
- [x] 5.6 (MANDATORY) Independent adversarial review by a separate subagent; fix findings until no Blocker or Major
- [x] 5.7 Re-run the MUST gates of `docs/base-standards.md` §9 after the last edit

## Workflow follow-up

- Commit, push, Pull Request, merge and archive each need the owner's authorisation.
- A quality run with the real model (a small fictitious set, questions judged by the owner) needs its own authorisation before the capability is used.
- Applying migration `0017` to a persistent database needs its own authorisation.
