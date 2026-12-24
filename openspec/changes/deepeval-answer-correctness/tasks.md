# Tasks

For every group with code: write the tests first and record the failing run in `reports/`. No task calls Gemini except
6.3, which needs the owner's authorisation.

## 0. Setup: Create Feature Branch (MANDATORY - FIRST STEP)

- [x] 0.1 Create `feature/deepeval-answer-correctness` from `main`, without the unrelated staged files; verify with `git status`

## 1. Isolated DeepEval project (needs authorisation to install)

- [x] 1.1 Create `backend/evaluation_deepeval/` with pinned `pyproject.toml`, `uv.lock` and `Dockerfile`; the image builds, `pip-audit` passes (gate E1), and `backend/uv.lock` and `backend/evaluation/uv.lock` are unchanged
- [x] 1.2 Read in the installed package how G-Eval calls a custom judge, its score scale, and what it writes or contacts; record it in `reports/` and update D3 to D5 with `/opsx:update` if it differs

## 2. Shared transport and engine profiles

- [x] 2.1 Tests that pin today's RAGAS report header, metrics and request counts; they pass before the refactor
- [x] 2.2 Move `GatedTransport` to `tests/evaluation/judge/transport.py` with tests (other host refused, no timeout refused, one gate retry); `backend/evaluation/verify_offline.py` still passes
- [x] 2.3 Make `scoring.py` take an engine profile (tests first); tests of 2.1 pass unchanged and `compare` of the archived RAGAS baseline against itself exits 0

## 3. Correctness, error types, labels and trial

- [x] 3.1 Correctness profile and committed evaluation steps; tests: missing reference, unusable score, footer and markers removed, follow-up history, settings recorded
- [x] 3.2 Error types: classification below the threshold only, `wrong_abstention` without a request, `not_classified` keeps the score, resume carries it over; tests first
- [x] 3.3 Labels and contrast; tests: missing label refuses a real run, disagreements both ways, labels absent from what the judge receives
- [x] 3.4 Correctness trial with gates E4 to E6 and worst-case preflight (ceiling 200); tests: pass, each gate failing, not measured when closed, unapproved controls refused
- [x] 3.5 Add the new modules to `test_judge_isolation.py`; the harness still imports nothing of `app` or of a scoring library

## 4. Results file

- [x] 4.1 `results.py` and its `export-results` command; tests: fields of the spec, null with reason, no texts, missing field refused, secrets absent
- [x] 4.2 Export the archived RAGAS baseline into the change's `reports/`; verify with `git status` that the archived report is unchanged

## 5. DeepEval adapter

- [x] 5.1 `deepeval_judge.py` and `score.py` with the custom judge over the shared transport; a full stand-in trial runs end to end
- [x] 5.2 `verify_offline.py` with `--network none`: request count equals gate count, cap refuses, no other host, no file outside the output, no key in output (gates E2 and E3); record the result

## 6. Labels, controls and the real run

- [x] 6.1 Draft the 12 controls in `deepeval_plan_v0_2.json` and a labelling sheet without any judged score; the owner approves the controls and thresholds (approved on 2026-12-23; `ans-hi09`, `follow-05` and `ans-bd02` rewritten and approved again the same day)
- [x] 6.2 An independent subagent without access to judged scores labels the 32 cases (owner decision of 2026-12-23); store them, marked `ai_assisted`, in `references/v0.2-correctness-labels.json`
- [x] 6.2a Labels state their origin and the report says an AI-assisted label is not a human validation; tests first
- [x] 6.3 With the owner's authorisation and cap, run the trial once; keep report, trace and ledger in `reports/`
- [x] 6.4 Write the decision report: gates, disagreements with labels, contrast with RAGAS per case, consumption, limits, recommendation; separate retrieval errors, abstentions and generation errors; export the results file

- [x] 6.5 Review comment on PR #162: a resume plans no classification for an unusable earlier result; test first (failed with 141 planned requests instead of 138), then the fix

## 7. Review and Update Existing Unit Tests (MANDATORY)

- [x] 7.1 Review the existing `test_judge_*` and `test_evaluation_*` tests against the refactor; no assertion weakened

## 8. Run Unit Tests and Verify Database State (MANDATORY)

- [x] 8.1 Run targeted and full backend suites on a disposable database, compare the database state before and after, and write `reports/YYYY-MM-DD-step-N+1-unit-test-and-db-verification.md`

## 9. Manual Verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 9.1 No endpoint changes, so curl testing is not applicable: run `export`, `score.py` against the stand-in, `compare` and `export-results` by hand and record the commands and outputs in `reports/`
- [x] 9.2 Record that E2E (Playwright) is not applicable: no file under `frontend/` or `backend/app` changed (`git diff --stat main`)

## 10. Update Technical Documentation (MANDATORY)

- [x] 10.1 `docs/development_guide.md`: how to build, check, run and compare; commands match the ones executed
- [x] 10.2 `docs/technical-debt.md`: limits of the correctness metric and the unaudited lock; `docs/api-spec.yml` and `docs/data-model.md` unchanged

## 11. Final verification

- [x] 11.1 Re-run the MUST gates of `docs/base-standards.md` section 9 after the last change (`ruff check --no-cache`, format, `mypy --strict`, tests, secret scan) and record them
- [x] 11.2 Independent adversarial review (`adversarial-review` skill); no open blocker or major finding

## Workflow follow-up

- Commit, pull request to `main`, merge and `/opsx:archive` only when the owner asks.
- `prompts.md` entry only with the owner's approval.
