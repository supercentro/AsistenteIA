# Tasks

No task of groups 0 to 9, except 9.8, calls Gemini or changes `.github/`. Tests come first in every group (base-standards §9.2).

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
- [x] 8.11 `docs/development_guide.md`, `docs/technical-debt.md` (TD-121, TD-122); gates of base-standards §9; `openspec validate --strict`; Pull Request
- [x] 8.12 Tag the images of the new revision and show the plan and the request margin to the owner

## 9. Reliability before the new calibration (no Gemini call except 9.8; tests first, failing run recorded)

- [x] 9.1 Work on `feature/rag-eval-answer-retry`, created from `main`
- [x] 9.2 Keep the second pilot: copy `run-2` (three attempts: reports, results, assessment, traces, ledgers, `run.json`, answers checkpoint, scoring input, launch logs) to `reports/pilot-run-2/` with a SHA-256 list and a summary, extend the byte-for-byte rule of `.gitattributes` to it, and commit the spent entries of the pipeline ledger and `pipeline-runs.json` with the authorisation back to the spent figure
- [x] 9.3 Failing tests, then the single retry of a failed answer call (passing reasons only, obtained answers never, margin, stop rule, records, plan text)
- [x] 9.4 Failing tests, then the request records and the kept unusable output, both engines and the answers; request bodies unchanged (`verify_offline.py` of both images)
- [x] 9.5 Failing tests, then the RAGAS diagnostic command with its cap, ledger mode and report
- [x] 9.6 Offline rehearsal with a failed answer once and twice and an unusable output; Docker resources before and after
- [x] 9.7 Gates of base-standards §9, independent adversarial review (budget, secrets in records, retry, diagnostic), documentation (`development_guide.md`, TD-118, TD-121, TD-122), `openspec validate --strict`, Pull Request
- [x] 9.8 With the owner's authorisation: tag the images of the merged revision, show the plan, run the diagnostic (at most 20 requests) and present its report; the owner decides whether calibration starts (`diagnostic-1`, 2026-12-27, 8 requests, both `reproducible`; the owner asked for the comparison of group 10 first)

## 10. Format comparison (no Gemini call except 10.6; tests first, failing run recorded)

- [x] 10.1 Work on a new branch from `main`; keep `diagnostic-1` (inputs, report, trace, log, ledgers, launch log) in `reports/diagnostic-1/` with a SHA-256 list, extend the byte-for-byte rule of `.gitattributes` to it, and commit its entry of the pipeline ledger
- [x] 10.2 Failing tests, then the schema format reachable from the diagnostic only; the body of a measurement run stays byte identical (`verify_offline.py`)
- [x] 10.3 Failing tests, then the comparison command: arms, order, cap, ledger mode, stop rules, review sheet and key, reading
- [x] 10.4 Offline rehearsal: request bodies of both arms compared field by field, unusable, empty and lost outputs; Docker resources before and after
- [x] 10.5 Gates of base-standards §9, independent adversarial review, documentation (`development_guide.md`, TD-118, TD-122), `openspec validate --strict`, Pull Request
- [x] 10.6 With the owner's authorisation: tag the images of the merged revision, show the plan, run the comparison once (at most 50 requests), present the sheet, then the reading; the owner decides (`comparison-1`, 2026-12-27, 30 requests, `meets`; the owner asked for the validation of group 11 before adopting)

## 11. Validation before adopting a format (no Gemini call except 11.6; tests first, failing run recorded)

- [x] 11.1 Work on a new branch from `main`; commit `reports/comparison-1/` (byte-for-byte rule in `.gitattributes`, its logs not ignored) and its ledger entry
- [x] 11.2 Failing tests, then the fixed cases, controls and expected verdicts (none for «natural groups» of `ans-ia02`), with a check that the inputs still hold the text they were written from
- [x] 11.3 Failing tests, then the validation command: order, cap, ledger, sheet without verdicts, key, reading by the absolute and relative criteria of decision 28
- [x] 11.4 Offline check of the request bodies of the three metrics and rehearsal with unusable, lost and always-accepting outputs; Docker resources before and after
- [x] 11.5 Gates of base-standards §9, independent adversarial review (the first one, 2026-12-28, failed: decision 29; review again), documentation (`development_guide.md`, TD-118, TD-122), `openspec validate --strict`, Pull Request
- [x] 11.6 With the owner's authorisation: tag the images, show the plan, run the validation once (at most 160 requests) as an independent process, present the blind sheet, then the reading; the owner decides on adoption. Done 2026-12-28: `does not meet`, **not adopted** (decision 32, `reports/validation-1/`)

## 12. Real measurement (each step needs the owner's authorisation; the format stays the function call; starting needs its own owner decision, the unusable outputs of `diagnostic-1` being unsolved; group 13 is meant to run first)

- [ ] 12.1 Read the current daily limit and show the plan to the owner
- [ ] 12.2 Three whole runs per engine of the new frozen revision, on separate days, one authorisation each (at most 300 requests each); the pilots do not count, and a run that is not whole is replaced only with a new authorisation
- [ ] 12.3 `calibrate`; present noise, threshold, class changes, retries and every real run with its state; the owner decides what is published and which run is the reference
- [ ] 12.4 Publish the approved files and entries in a reviewed Pull Request; update TD-121

## 13. Judge model experiment (before group 12; no provider call except 13.4, 13.5 and 13.6; tests first, failing run recorded)

- [x] 13.1 Work on a branch from `main`
- [x] 13.2 Failing tests, then the diagnostic of arms A and B: model by arm, order, caps, ledger, thinking tokens recorded apart, sheets without model or score, readings of decision 36 with technical and semantic failures apart
- [x] 13.3 Offline check that the bodies of A and B are identical and rehearsal of both stages; gates of base-standards §9, independent adversarial review, documentation, `openspec validate --strict`, Pull Request
- [x] 13.8 Stage 2 on the ground of stage 1: revision, code, image and inputs checked before reserving and when reading both stages; failing test first, incremental review (before 13.4)
- [x] 13.4 The owner reads the daily limit of both models; with authorisation, stage 1 once (cap 50), blind sheet, reading
- [ ] 13.9 Record the first session (`inconclusive`) and its evidence, ledger 730/713, by Pull Request
- [ ] 13.10 Once decision 37 is approved: failing tests, then the second session option and its conditions; offline check that the request bodies are unchanged, rehearsal, gates, independent review, Pull Request
- [ ] 13.11 With another authorisation (ledger 763) and the daily limits read again: second session once (cap 50), blind sheet, reading beside the first
- [ ] 13.5 Only if B meets stage 1: with another authorisation, stage 2 once (cap 160), blind sheet, reading
- [ ] 13.6 Only if B does not meet and the owner approves OpenAI: plan its client with another update of the tasks, then A and C by the same stages
- [ ] 13.7 Record the reading and the owner's decision; no model is adopted by this group
