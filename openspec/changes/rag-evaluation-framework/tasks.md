# Tasks

Nothing here starts without the owner's authorisation to apply. Tasks marked **[AUTH]** need their own authorisation. No task changes `backend/app`, the workflows, the standards, the skills or the hooks. Tests come first and each failing run is recorded in `reports/`.

## 0. Setup (MANDATORY - first)

- [x] 0.1 Create branch `feature/rag-evaluation-framework` from `main` in a new worktree `AsistenteIA-ragfw-wt` (short name: Windows path limit) with only this change's files; verify with `git status` that the files staged in the main folder are not included
- [x] 0.2 Create a disposable PostgreSQL+pgvector container on its own network; verify the harness guard refuses a non-test database and that the owner's stack is untouched

## 1. References

- [x] 1.1 Record the owner's validation of `reference-answers.md` (approved, corrected or rejected per case); verify every one of the 32 cases has a status
- [x] 1.2 Write tests for the reference loader (missing, unapproved, unknown case id), then add the loader and `references/v0.2.json`; verify the tests pass and `golden_set_digest` still starts with `568aef76a3d0`

## 2. Scoring input (no Gemini)

- [x] 2.1 Write tests: digest mismatch, unreproducible block, no block, rebuild failure; then implement the export that reuses `rebuild_contexts` and `check_answer`; verify the tests pass
- [x] 2.2 Export the baseline source file with the real local embedder; verify 32 cases exported, each reproducible, or list the exceptions and stop for the owner

## 3. Latency and tokens

- [x] 3.1 Write tests with a fake model (usage present, absent, malformed, failed call), then record the figures in `llm.py` and `runner.py` and add them to the report; verify tests pass and deterministic metrics are unchanged against the characterization test
- [x] 3.2 Run retrieval mode twice; verify identical metrics and latency shown apart

## 4. Scorer logic (fake judge, no dependencies)

- [x] 4.1 Write tests for ledger, cap, two-failure stop, not-scored handling, secret scrubbing and report header; verify they fail
- [x] 4.2 Move the refusal error so that `budget.py` no longer imports `app`, implement the judge interface, fake judge, request counter, ledger use and report; verify the tests pass and the module imports only the standard library and `tests.evaluation`
- [x] 4.3 Mutation check of the cap and of the not-scored rule; record that a test fails in each case
- [x] 4.4 Write failing tests, then: one retry per transient failure after a wait, counted against the cap, and stop after three failed calls in a row; verify them, a mutation check, and the adapter against the stand-in API
- [x] 4.5 Write failing tests, then: resume a run from the trace and fingerprint of an earlier directory, with preflight counting only what is missing, and gates not measured when only transient losses keep them from passing; verify them and a resume against the stand-in API
- [x] 4.6 Write failing tests, then: remove citation markers from the text judged for relevancy and correctness (coverage since 4.11); verify them and the request bodies against the stand-in API
- [x] 4.7 Write failing tests, then close review 4 findings 1 to 4 and 6: endpoint in the fingerprint and revision required for real runs, outcomes in the trace with unusable ones final, G5/G6 best-case rule, losses not counted as unusable; verify them, a mutation check and the stand-in API
- [x] 4.8 Write failing tests for `score.py` (with a fake adapter), then replace the trace and manifest whole and leave no directory after a refused authorisation; record finding 7 in the debt register; verify
- [x] 4.9 Focused independent review of 4.7 and 4.8; verify no open blocker or major
- [x] 4.10 Write failing tests, then raise the spike ceiling to 200 (owner decision) and label every report as real or simulated; verify
- [x] 4.11 Write failing tests, then replace factual correctness by reference answer coverage (one direction, `reference_coverage`, 5 requests per case) and label it in the reports; verify them and against the stand-in API
- [x] 4.12 Cut from the references what their questions do not ask and adjust the standalone questions; changed rows go back to pending; present them to the owner
- [x] 4.13 Write failing tests, then record the partial material coverage of a case in the references and name it in the reports; verify them and against the stand-in API
- [x] 4.14 Focused independent review before the baseline; verify no open blocker or major
- [x] 4.15 Write failing tests, then fix its findings: a stand-in report is never compared with a real one and the full report says which it is; correct the stale budget and command documents

## 5. Spike

- [x] 5.1 **[AUTH: installation]** Create `backend/evaluation/` with `pyproject.toml`, `uv.lock` and the RAGAS adapter; verify G1 with `pip-audit` and that `backend/pyproject.toml` and `backend/uv.lock` have no diff
- [x] 5.2 Verify G2 and G3 with a stub HTTP endpoint and no real key: requests counted, cap refuses, no other host contacted
- [x] 5.3 **[AUTH: judge requests, ceiling 200 since the owner decision of 2026-12-22]** Run 10 cases twice plus 4 unfaithful controls; record requests per case, G4, G5, G6
- [x] 5.4 Write `reports/<date>-tool-decision.md` with the gate results and the recomputed baseline estimate; stop for the owner's decision. If a gate fails, **[AUTH]** repeat 5.1 to 5.3 with DeepEval (ceiling 110) and keep only one library

## 6. Baseline and comparison

- [x] 6.1 Write tests for the comparison (incompatible header field, deterministic drop, difference inside and above the noise), then implement it; verify they pass
- [x] 6.2 Write tests for the human-label contrast, then implement it; verify they pass
- [x] 6.3 **[AUTH: judge requests, ceiling 250]** Score the 32 cases; verify the report states scored and unscored counts and publish it under `reports/`
- [ ] 6.4 **[AUTH: generator requests, ceiling 50 - optional]** Run answers mode once for latency and tokens with a new ledger; verify the report, or record that the figures are absent
- [x] 6.5 Run the comparison of the baseline against itself; verify no regression and no flagged case

## 7. Verification and documentation

- [x] 7.1 Review and update existing unit tests (MANDATORY); verify the evaluation tests pass unchanged except where this change requires it
- [x] 7.2 Run unit and integration suites and verify database state before and after (MANDATORY); report `reports/YYYY-MM-DD-step-7-2-unit-test-and-db-verification.md`
- [x] 7.3 Manual verification (MANDATORY, adapted): no endpoint changes, so curl does not apply; the agent runs each documented command and records its output
- [x] 7.4 E2E: not applicable, no frontend or user-facing change; record that statement in the report
- [x] 7.5 Update `docs/development_guide.md` (commands, budget, CI/CD proposal for the later story) and `docs/technical-debt.md` (TD-067, adapter outside CI, isolated lock not audited by CI) (MANDATORY); verify each documented command matches 7.3
- [x] 7.6 Correct the purpose of `openspec/specs/rag-evaluation/spec.md` about the answers baseline; verify `openspec validate --specs --strict`
- [x] 7.7 Independent adversarial review (new dependencies, data sent to a third party); record findings and verdict with no open blocker or major
- [x] 7.8 Final gates: `ruff check --no-cache`, `ruff format --check`, `mypy --strict` (in a container), tests, secrets check, `openspec validate rag-evaluation-framework --strict`, re-run after the last change

## Workflow follow-up

- Pull Request to `main`, then archive; remove the worktree under the lifecycle policy.
- Propose the CI/CD integration as a separate story.
