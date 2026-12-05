# Tasks

Staged (decision E1). Stage A (offline, without Gemini) and stage B (the six real runs, each with its own authorisation of the owner) are done; the closing documentation (5.1) and the final checks (5.2) are done; the change is not archived, and the owner's decisions on TD-062, the unsupported-source metric and the English sentence of `step_by_step` stay open. Report files follow `docs/openspec-tasks-mandatory-steps.md`.

## 0. Setup: approvals and feature branch (MANDATORY - FIRST STEP)

- [x] 0.1 The owner approved E1 to E5 on 2026-12-04; the artifacts match them
- [x] 0.2 Independent adversarial review of the planning artifacts and of the offline implementation; no open Blocker or Major
- [x] 0.3 Create and verify branch `feature/student-preferences-real-model-evaluation` from the current `origin/main`

## 1. Harness (tests first) - stage A

- [x] 1.1 Failing tests: `--force-preference` with `--llm gemini` is refused outside the `answers` mode and without `--allow-real-llm`, a ledger that covers the requests or a new authorisation, and is accepted with them (fake client, no network); duplicate or unknown columns stay refused; the header and the ledger note carry the stored option; the header carries the version and the digest of the golden set
- [x] 1.2 Relax the refusal in `backend/tests/evaluation/__main__.py` under those conditions; add the option and the digest to the report header and the ledger note; tests of 1.1 pass; the real-model tests stay deselected in CI
- [x] 1.3 Comparison tool (`python -m tests.evaluation.compare`): paired comparison of the baseline, the repeated baseline and each option with the approved criterion (critical indicators, margin of 10 points, inconclusive state), refusal of runs with different golden-set digest, model, embedder or revision, exploratory wording; unit tests with fake reports for every scenario of the spec, with mutation checks
- [x] 1.4 The independent ledger of this evaluation (`reports/real-request-ledger.json`, `authorised_total` 0, `spent` 0) and a test that no run can start with it

## 2. Review and Update Existing Unit Tests (MANDATORY)

- [x] 2.1 Review and update the existing evaluation tests affected by 1.2 and 1.3

## 3. Run Unit Tests and Verify Database State (MANDATORY)

- [x] 3.1 Targeted then full unit (2354 passed) and integration without the role-bound marker (1349 passed) suites on a disposable cluster, `ruff` and `mypy --strict`, database state verified afterwards; the role-bound and privilege suites were not run because nothing in `backend/app`, the schema or the privileges changed (CI runs them)
- [x] 3.2 Dry run with the real local embedder and the fake model for the baseline and one forced option (no provider call): count of model calls, report header, comparison on the fake reports; written in `reports/`
- [x] 3.3 Independent adversarial review of the offline implementation (same review as 0.2); no open Blocker or Major

## 4. The real runs - stage B (done on 2026-12-05, one authorisation per run)

- [x] 4.1 With the quota read again in AI Studio and a new `authorised_total` set by the owner for each run, run the baseline, the repeated baseline and the four options on a disposable database with fictitious data, one run at a time, and keep the reports (ledger: `authorised_total` 270, `spent` 270, six entries of 45; reports `2026-12-05-stage-b-run-1…5` and `stage-b/`)
- [x] 4.2 Apply the approved criterion per option with the comparison tool and write the exploratory verdict, stating what the result does not prove (`reports/2026-12-05-stage-b-final-report.md`, `stage-b/comparison/`: FAIL for step_by_step and detailed, inconclusive for brief and with_examples)

## 5. Documentation and close (MANDATORY)

- [x] 5.1 Record the result in `docs/technical-debt.md` (TD-087 (d)) and `docs/roadmap.md`; `prompts.md` only with the owner's approval (not touched; pending)
- [x] 5.2 All MUST gates of `docs/base-standards.md` section 9 after the last change; `openspec validate --all --strict` passes (documentation-only closing change: the MUST gates of section 9 are rerun after the last change by the CI of its pull request on the head commit, backend, frontend and privileges jobs, which must be green before the merge; locally `openspec validate --all --strict` 36 of 36, table columns, line endings and secret scan checked)
