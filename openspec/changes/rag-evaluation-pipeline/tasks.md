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
- [ ] 7.2 Final gates of base-standards §9, `openspec validate --strict`, Pull Request

## 8. Real measurement (each step needs the owner's authorisation; blocked until then)

- [ ] 8.1 Read the current daily limit and show the plan to the owner
- [ ] 8.2 Three runs of one frozen revision, on separate days, one authorisation each (at most 300 requests each)
- [ ] 8.3 `calibrate`; present noise, threshold and answer changes; the owner decides what is published and which run is the reference
- [ ] 8.4 Publish the approved files and entries in a reviewed Pull Request; update TD-121
