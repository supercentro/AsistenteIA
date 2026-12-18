# Tasks

Tests come first in every group; each records its failing run in `reports/` before the code
(`docs/base-standards.md` §9.2). Databases are disposable; no persistent database is written, and the
branch is never started with `docker compose up` against a persistent volume. No model is called.
Nothing starts until group 0 is complete. The work is done in the worktree `AsistenteIA-feature4`,
because the main stack mounts the main folder.

## 0. Setup: Create Feature Branch (MANDATORY - FIRST STEP)

- [x] 0.1 Create `feature/learning-difficulty-signals` from `main`; verify with `git status` that no foreign file is included
- [x] 0.2 Record in `reports/` the owner's authorisation to implement, the approval of the two new settings, the approved wording of `design.md` DD9 (profiling exception, public variable, R-D10), the roadmap divergence and the acceptance of the validation by proxy; write that wording in the named documents and `openspec/config.yaml`; stop if any is missing

## 1. Technical validation of the rules (done during planning)

Planning work, done before Step 0; the implementation order starts at Step 0.

- [x] 1.1 Complete the catalogue (`v2-draft`), run `reports/validation/technical_checks.py` and freeze it (`reports/validation/frozen.sha256`)
- [x] 1.2 Have an agent that had not seen the catalogue write the held-out set in the protocol composition (`examples/held-out/`); this replaces the person of the protocol and is recorded as a deviation
- [x] 1.3 Measure once with `reports/validation/measure.py`, without tuning: precision 0.90 (27 of 30), recall 0.36, verdict pass (`reports/2026-11-28-validation.md`)
- [x] 1.4 After the corrections of 2.5, freeze the rules, have an agent that has not seen them write a new held-out set with negations and ambiguous expressions, and measure once with the product rules, without tuning (owner, 2026-11-29)

## 2. Rules

- [x] 2.1 Write failing unit tests for the word trie, normalisation, whole words, excluded phrases (including "si, no entiendo" as a declaration), declaration, context-dependent, the catalogue constant (no duplicate or empty entry) and hostile or very long input
- [x] 2.2 Write failing unit tests for topic attribution and the declaration signal: every scenario of the spec and the attribution cases of `examples/` copied under `backend/tests/` (chain expectations are not product tests): gap of 30 and 31 minutes, two conversations, a group that is not a turn, unrelated turn, other topic, several topics, counting start, one count per student, and that deleting, editing or defining the topics of one document changes no other figure
- [x] 2.3 Write failing unit tests for the figures rule (4, 5, almost everyone), order and the absence of withheld information
- [x] 2.4 Implement the rules as pure functions with the catalogue as a versioned constant; tests, types and lint pass, a mutation of the gap and of each minimum makes a test fail, and, on a copy of the held-out set under `backend/tests/` (development data from then on), the product functions give the same prediction for every item as `reports/validation/reference_rules.py`
  - Later (2.5): one deliberate difference with the reference, a denial it counted (`NOW_DENIED`).
- [x] 2.5 After the independent review: failing tests first, then negation inside a clause, the candidate expressions kept, reading without Unicode decomposition and the bound of 300 + 300 characters; mutations of each new rule make a test fail

## 3. Read and route

- [x] 3.1 Write failing integration tests: owner, other teacher, student, anonymous, each switch off, other subject, not enrolled and unenrolled student, deleted conversation and document, fewer than five askers, no topic, open week, parameters ignored, nothing stored, read-only snapshot on one pooled connection, the application database role, question marker absent from response and logs, database failure
- [x] 3.2 Write a failing privacy test with a control on the same data for the unenrolment marker, and passing demonstrations of the open risks: exact figures with ten controlled accounts and one real student, the weekly delta and a row that disappears
- [x] 3.3 Implement repository read, service, `TEACHER_SIGNALS_ENABLED` and the route; tests pass and the activity and ranking tests are unchanged and green
- [x] 3.4 Measure time and memory of the read at the volumes of TD-076 and record them; stop for an owner decision if either exceeds the ranking's by more than half
  - Done: measured on the final code, the limit is exceeded with hostile input, stopped for the decision. Owner, 2026-11-29: accepted only for experimental integration with fictitious data and switches off; not mitigated, TD-082 open (`reports/2026-11-29-step-12-owner-decisions.md`).
- [x] 3.5 Failing tests first, then the repository returns of a long question only the parts that are read and of an answer only its citation markers; measure again with adversarial input and concurrent reads

## 4. Contract

- [x] 4.1 Write a failing contract test for the operation in `backend/tests/unit/test_api_contract.py`, add it to `docs/api-spec.yml`, run `npm run generate:api` and `npm run check:api-types`, add the settings to the example environment files with `false`

## 5. Frontend

- [x] 5.1 Draft the Spanish copy in the strings file and get the owner's approval before the feature is finished (owner, 2026-11-29: the view is coded with the draft)
  - Approved by the owner on 2026-11-29 (`reports/2026-11-29-step-12-owner-decisions.md`).
- [x] 5.2 Write failing component tests: switches, roles, loading, error and retry, empty state, table, rules and note, the omission statements with and without rows, no score, grade or level, student address, one request, existing dashboard and ranking unchanged, keyboard
- [x] 5.3 Implement service, hook, page, route and the link on the subject page, leaving dashboard and ranking files unchanged; tests, lint, types and format pass

## 6. Review and Update Existing Unit Tests (MANDATORY)

- [x] 6.1 Review the tests and files this change touches but no test reads (lesson L26), including route and role coverage of the privilege gate; record the review

## 7. Run Unit Tests and Verify Database State (MANDATORY - AGENT MUST EXECUTE)

- [x] 7.1 Capture the disposable database baseline, run targeted and full suites, verify the state afterwards and write `reports/YYYY-MM-DD-step-7-unit-test-and-db-verification.md`

## 8. Manual Endpoint Testing with curl (MANDATORY - AGENT MUST EXECUTE)

- [x] 8.1 Against a real server on a disposable database with fictitious data and fake model: populated, empty, refusals and switches off; record commands and responses and restore the state

## 9. E2E Verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 9.1 Playwright MCP walkthrough of the page, a 320 px check and unchanged dashboard and ranking; record and restore
- [x] 9.2 Add the Playwright Test spec for the flow and run `npm run test:e2e`

## 10. Update Technical Documentation (MANDATORY)

- [x] 10.1 Update `docs/development_guide.md`, `docs/roadmap.md`, `docs/data-model.md`, `docs/backend-standards.md` §9 and register every open risk of `design.md` in `docs/technical-debt.md`; verify links and that none is marked accepted without the owner's words

## 11. Independent review

- [x] 11.1 Independent `adversarial-review` by a separate session; fix findings; no open Blocker or Major other than the registered open risks, which keep the change unclosable until the owner decides; report in `reports/`
  - Met on 2026-11-29: PASS WITH GAPS; the only Major is the cost, registered (TD-082) and accepted only for
    experimental integration. The change stays unclosable while the risks are open.
- [x] 11.2 Re-run every gate after the last change and `openspec validate learning-difficulty-signals --strict`
  - Done on the final code (step-7 report, last section). Any later change needs it again.

## Workflow follow-up

- Before any use beyond development: a teacher reviews the catalogue and a person labels a new held-out set (pedagogical validation, not done).
- Commit, Pull Request and merge only with the owner's authorisation.
- No enablement with real data: it needs the legal evaluation, the policy text, a consent version and
  a decision on the open risks.
- Archive stays blocked while the activity risks it builds on are open.
