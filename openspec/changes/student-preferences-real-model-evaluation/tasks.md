# Tasks

Planning only: nothing below is started. No real call, no Gemini key use and no code change happens before the owner approves decisions E1 to E5 of `design.md`. Report files follow `docs/openspec-tasks-mandatory-steps.md`.

## 0. Setup: approvals and feature branch (MANDATORY - FIRST STEP)

- [ ] 0.1 The owner answers E1 to E5 of `design.md` and the artifacts are updated to match
- [ ] 0.2 Independent adversarial review of the planning artifacts; no open Blocker or Major
- [ ] 0.3 Create and verify branch `feature/student-preferences-real-model-evaluation` from the current `origin/main`

## 1. Harness (tests first)

- [ ] 1.1 Failing tests: `--force-preference` with `--llm gemini` is refused without `--allow-real-llm`, a cap or a ledger that covers the requests, and accepted with them (with a fake client); duplicate or unknown columns stay refused
- [ ] 1.2 Relax the refusal in `backend/tests/evaluation/__main__.py` under those conditions; tests of 1.1 pass; the real-model tests stay deselected in CI
- [ ] 1.3 A comparison report: baseline against each option with the shares, counts, calls spent, failures excluded and the per-option verdict of the approved criterion; unit tests with fake rows, including the small-sample and excluded-failure scenarios

## 2. Review and Update Existing Unit Tests (MANDATORY)

- [ ] 2.1 Review and update the existing evaluation tests affected by 1.2 and 1.3

## 3. Run Unit Tests and Verify Database State (MANDATORY)

- [ ] 3.1 Targeted then full unit and integration suites on a disposable cluster, `ruff` and `mypy --strict`, database state verified afterwards

## 4. The real run (MANDATORY - AGENT MUST EXECUTE only with the owner's authorisation E1)

- [ ] 4.1 With the ledger edited by the owner, run the baseline and the four options on a disposable database with fictitious data, one run at a time, and keep the reports
- [ ] 4.2 Apply the approved criterion per option and write the verdict, stating what the result does not prove

## 5. Documentation and close (MANDATORY)

- [ ] 5.1 Record the result in `docs/technical-debt.md` (TD-087 (d)) and `docs/roadmap.md`; `prompts.md` only with the owner's approval
- [ ] 5.2 Independent adversarial review of the evidence; no open Blocker or Major
- [ ] 5.3 All MUST gates of `docs/base-standards.md` section 9 after the last change; `openspec validate --all --strict` passes
