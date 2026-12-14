# Tasks

Tests come first in every group; record the failing run in the report (`docs/base-standards.md` section 9.2). No real Gemini call.

## 0. Setup

- [x] 0.1 Work on branch `feature/practice-question-output-hardening` from `main` and verify with `git branch --show-current`

## 1. Structured answer

- [x] 1.1 Write failing unit tests: the Gemini client passes the structure only when given, the chat passes none, the metering still observes the response
- [x] 1.2 Add the optional structure to the model interface, the fake and Gemini, and pass it from the generation; verify 1.1 and the existing chat tests

## 2. Rules

- [x] 2.1 Write failing unit tests: copied instructions inside and outside the list, case and spacing variants, ordinary text not refused, normalisation of question texts
- [x] 2.2 Implement both checks and the new sentence of the instructions; verify 2.1

## 3. Storage and API

- [x] 3.1 Write failing integration tests: shuffled draft keeps the correct text, edit keeps order, duplicate in the bank and in the same answer, all duplicates, same text in another document, two concurrent generations, limit of 100, refused answer stores nothing
- [x] 3.2 Implement shuffle, duplicate exclusion and `duplicates` in the response; verify 3.1
- [x] 3.3 Update `docs/api-spec.yml`, regenerate the frontend types and verify `npm run check:api-types`

## 4. Teacher page

- [x] 4.1 Write a failing component test for the message with and without duplicates
- [x] 4.2 Implement it with the strings in the single strings file; verify 4.1

## 5. Verification

- [x] 5.1 (MANDATORY) Review and update existing unit tests affected by the change
- [x] 5.2 (MANDATORY) Run unit and integration tests with database state before and after; write `openspec/changes/practice-question-output-hardening/reports/YYYY-MM-DD-unit-tests.md`
- [x] 5.3 (MANDATORY, AGENT MUST EXECUTE) Exercise the generation with curl against a real Uvicorn on a disposable database with the fake model, restore its state, and record it
- [x] 5.4 (MANDATORY, AGENT MUST EXECUTE) Verify the page with Playwright MCP and run Playwright Test
- [x] 5.5 (MANDATORY) Update `docs/development_guide.md` and `docs/technical-debt.md` (TD-104 and the limits of this change)
- [x] 5.6 (MANDATORY) Independent adversarial review by a separate subagent; fix findings until no Blocker or Major
- [x] 5.7 Re-run the MUST gates of `docs/base-standards.md` section 9 after the last edit

## Workflow follow-up

- Commit, push, Pull Request, merge and archive each need the owner's authorisation.
- A new real-model run (at least the injected document, with criteria fixed beforehand) needs its own authorisation before the capability is used.
