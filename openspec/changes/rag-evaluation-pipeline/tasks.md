# Tasks

No task of groups 0 to 7 calls Gemini or changes `.github/`. Tests come first in every group (base-standards §9.2).

## 0. Branch

- [x] 0.1 Work on `feature/rag-evaluation-pipeline`, created from `main`

## 1. Assessment rules

- [x] 1.1 Failing tests for every new scenario of `rag-regression-detection` (absent reasons, expected cases, new answer, three runs), then run them and record the failure
- [x] 1.2 `absent` in the stored schema, expected cases in the manifest (with the test that derives them from the golden set), assessment changes
- [x] 1.3 API tests (roles included), `docs/api-spec.yml` and the existing tests that assume two calibration runs
- [x] 1.4 Screen: reasons of lost and missing cases, with component tests

## 2. Resumable answers and one-pass correctness

- [x] 2.1 Tests, then the per-answer checkpoint and its resume in the harness
- [x] 2.2 Tests, then `score.py --regression` for DeepEval; `verify_offline.py` in its isolated image

## 3. Orchestrator

- [x] 3.1 Tests with a fake command runner for stages, states, exit codes, resources created and removed, and secrets
- [x] 3.2 Tests, then the pipeline ledger: reservation, stage ledgers, settlement, daily limit, killed process
- [x] 3.3 Tests, then plan mode, retrieval gate, resume and the report with `assess`

## 4. Calibration

- [x] 4.1 Tests with synthetic runs, then `calibrate` and the test that recomputes shipped entries

## 5. Offline rehearsal

- [x] 5.1 `--rehearse` end to end in real containers without external network; kill it once and resume it; report in `reports/`
- [x] 5.2 Verify that no other container, volume or network changed (before and after)

## 6. Verification

- [x] 6.1 Step N: review and update the existing unit tests
- [x] 6.2 Step N+1: unit and integration suites with database state before and after; report
- [x] 6.3 Step N+2: curl on the changed operations, denied roles included; report
- [x] 6.4 Step N+3: browser verification (Playwright MCP) and the Playwright suite; report
- [x] 6.5 Independent adversarial review (budget, secrets, resume, verdict); fix blockers and majors

## 7. Documentation

- [x] 7.1 Step N+4: `docs/development_guide.md`, `docs/technical-debt.md` (TD-121 and the new limits)
- [x] 7.2 Final gates of base-standards §9, `openspec validate --strict`, Pull Request

## 8. Integrity after the pilot run (no Gemini call; tests first, failing run recorded)

- [x] 8.1 Work on `feature/rag-eval-calibration-integrity`, created from `main`
- [x] 8.2 Keep the pilot: copy `run-1` (reports, results, assessment, traces, ledgers, `run.json`) to `reports/pilot-run-1/` with a SHA-256 list and a summary, and commit the spent entry of the pipeline ledger with the authorisation back to the spent figure
- [x] 8.3 Fixture corpus from the archived and pilot answers with the class of each text, labelled by reading before the rule is written; present the classes to the owner before the Pull Request
- [x] 8.4 Failing tests, then rule `refusal-2`, the case flag and the metric setting in export, both engines and result files
- [x] 8.5 Failing tests, then the single retry of an unusable score (value-blind, margin, resume, records, plan text) in both engines
- [x] 8.6 Failing tests, then `calibrate` pairing by class and reporting changes, and the reference-by-order check
- [x] 8.7 Failing tests, then the application: stored flag, lost and gained rules, paired means, `docs/api-spec.yml`, case mark in the screen; archived results unchanged
- [x] 8.8 Offline rehearsal with a stand-in that returns an unusable output once and twice; Docker resources before and after
- [x] 8.9 Rerun the verification of group 6 (suites with database state, curl, browser) and reports
- [x] 8.10 Independent adversarial review (classification leniency, retry, calibration selection); fix blockers and majors
- [ ] 8.11 `docs/development_guide.md`, `docs/technical-debt.md` (TD-121, TD-122); gates of base-standards §9; `openspec validate --strict`; Pull Request
- [ ] 8.12 Tag the images of the new revision and show the plan and the request margin to the owner

## 9. Real measurement (each step needs the owner's authorisation; blocked until then)

- [ ] 9.1 Read the current daily limit and show the plan to the owner
- [ ] 9.2 Three whole runs of the new frozen revision, on separate days, one authorisation each (at most 300 requests each); the pilot does not count, and a run that is not whole is replaced only with a new authorisation
- [ ] 9.3 `calibrate`; present noise, threshold, class changes, retries and every real run with its state; the owner decides what is published and which run is the reference
- [ ] 9.4 Publish the approved files and entries in a reviewed Pull Request; update TD-121
