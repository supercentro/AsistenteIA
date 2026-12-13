# Tasks

## 0. Setup (MANDATORY - FIRST STEP)

- [x] 0.1 Work on `feature/chat-fail-fast-and-previews`, created from `main`

## 1. Bounded provider calls (TDD)

- [x] 1.1 Failing tests against a local fake provider server with the real client: persistent 429, one 503 then an
  answer, a silent server, invalid setting; record the failing run
- [x] 1.2 `CHAT_LLM_MAX_ATTEMPTS`, total deadline, `.env.example`; tests pass; usage metering still counts attempts
- [x] 1.3 Check that the offline evaluation harness and its request ledger still count correctly

## 2. Conversation previews (TDD)

- [x] 2.1 Failing unit tests of the preview text and integration tests of `GET /conversations` (order, isolation,
  teacher refused, one query for the list); record the failing run
- [x] 2.2 Repository, service and endpoint; tests pass under the restricted database role
- [x] 2.3 `docs/api-spec.yml` description and generated frontend types

## 3. Review and update existing unit tests (MANDATORY)

- [x] 3.1 Update the tests that expect a null preview or the previous client arguments; list what changed

## 4. Unit tests and database state (MANDATORY)

- [x] 4.1 Unit and integration suites, lint and types, on disposable databases; report in `reports/`

## 5. Manual verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 5.1 Disposable stack with the fake provider: `curl` the list and a failing question; report

## 6. End to end (MANDATORY - AGENT MUST EXECUTE)

- [x] 6.1 Playwright: the conversation list shows previews and the failure message; main flow E2E still passes

## 7. Documentation (MANDATORY)

- [x] 7.1 `docs/development_guide.md`; TD-096, TD-059 and TD-066 in `docs/technical-debt.md`

## 8. Review and gates

- [x] 8.1 Independent `adversarial-review` with no open blocker or major
- [x] 8.2 MUST gates of `docs/base-standards.md` section 9 after the last change; `openspec validate --strict`
