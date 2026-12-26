# Tasks

No task calls Gemini or changes `.github/`. TDD: record the failing run of each group before its code.

## 0. Setup (MANDATORY - FIRST STEP)

- [x] 0.1 Work on `feature/rag-regression-detection` (from `main`, worktree `AsistenteIA-kan8-wt`); verify with `git status` and that `main` has no newer commits to bring in

## 1. Retrieval regression (backend-developer)

- [x] 1.1 Failing tests for per-case outcomes in the harness report and the embedding model in its header; verify they fail for the missing fields
- [x] 1.2 Record the outcomes and the header field; verify the unit tests, the harness integration test and the characterization test pass, updating the latter only for the added fields
- [x] 1.3 Failing tests for the comparison: each scenario of the two retrieval requirements, including a lost source offset by a rising aggregate, a case without outcome (alone and beside an observed loss), and every exit code
- [x] 1.4 Implement `tests/evaluation/retrieval_regression.py` (compare and write-reference); verify 1.3 passes and a mutation of the lost-source rule makes a test fail
- [x] 1.5 Produce two local-embedder retrieval reports on a disposable database and write `retrieval_reference.json`; verify both are identical per case and keep the reports under `openspec/changes/rag-regression-detection/reports/`
- [x] 1.6 Document the commands, exit codes and how a reference is replaced in `docs/development_guide.md`; verify the documented command runs as written

## 2. Assessment of judged runs (backend-developer)

- [x] 2.1 Failing unit tests for each scenario of the judged requirements, with synthetic fixtures that never ship (better means with fewer answers, swapped answers, missing score, missing cases only, missing case beside an abstention, low mean over a partial run, uncalibrated, invalid calibration, other series, unreadable reference)
- [x] 2.2 Implement `calibrations[]`, one baseline per series, `rag_quality_assessment.py` and `assessment` in the summary; verify 2.1 passes and mutations of the lost-answer, technical-gap and uncalibrated rules make tests fail
- [x] 2.3 Update `test_quality_data.py` (empty calibrations, one baseline per series) and the integration tests of the quality API, keeping the 401, 403 and switch-off cases; verify they pass and the two shipped runs read `reference`, uncalibrated
- [x] 2.4 Update `docs/api-spec.yml` and the manifest section of `docs/development_guide.md`; verify the contract tests pass

- [x] 2.5 Rules of the adversarial review (M2, M3), tests first: a new answer without score, a reference with an unscored answer and a reference with fewer cases read `incomplete`; contract and types updated

## 3. Quality screen (frontend-developer)

- [x] 3.1 Regenerate the API types; verify `npm run check:api-types`
- [x] 3.2 Failing component tests for each scenario of «Runs show their assessment»
- [x] 3.3 Show status and reasons in Resumen and Ejecuciones, the status on history rows and chart labels, with texts in `strings.es`; verify 3.2 passes and `typecheck`, `lint`, `format:check`
- [x] 3.4 Update `e2e/admin-quality.mocked.spec.ts` (reference state, a synthetic regression and a synthetic incomplete run, both themes, narrow window, accessibility scan); verify `npm run test:e2e`

- [x] 3.5 Name the gaps of the reference apart among the reasons, test first; verify the frontend gates

## 4. Verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 4.1 Review and update existing unit tests (step N); verify no quality test relies on `noise` or one baseline per engine
- [x] 4.2 Run targeted then full suites with database state before and after (step N+1); report `reports/YYYY-MM-DD-step-N+1-unit-test-and-db-verification.md`
- [x] 4.3 curl the three quality operations on a disposable stack, with 401, 403, 404 and 422, leaving the owner's stack and database untouched (step N+2); report in `reports/`
- [x] 4.4 Verify the screen in a real browser against that stack (step N+3); report in `reports/` and remove the stack
- [x] 4.5 Independent adversarial review by a separate clean-context agent; no open blocker or major finding
- [x] 4.6 Documentation closure (step N+4): `docs/technical-debt.md` (manual retrieval check, nothing calibrated, chance abstentions, absent cases without a recorded reason, TD-120 (1)) and `update-docs`
- [x] 4.7 Run every MUST gate of `docs/base-standards.md` §9 after the last change and `openspec validate rag-regression-detection --strict`

## Workflow follow-up

- Pull Request to `main`, then `/opsx:archive`; record in `prompts.md` only with the owner's approval.
- Phase 2 (judged pipeline and calibration) is proposed as its own change.
