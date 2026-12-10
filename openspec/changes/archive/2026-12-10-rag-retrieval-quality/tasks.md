# Tasks

> Planning of 2026-12-09. **Decisions D-Q1 to D-Q6 approved by the owner on 2026-12-09** (below); implementation authorised for the harness, the golden set `v0.3-draft`, the offline measurement and the minimal switch `CHAT_RETRIEVAL_CONTEXT`, **off by default**. Closed by the owner: R-D6 (context of the previous turn only, no rewriting, hybrid search or reranker), offline evaluation with no Gemini call or quota, no change of API, schema, grants or contracts. No task calls a model or moves the ledger. No commit, push, pull request, merge or archive without a new authorisation. Follows `docs/openspec-tasks-mandatory-steps.md`.

## Decisions of the owner (approved 2026-12-09)

- **D-Q1** Context variants allowed for the evaluation: V1 (previous question), V2 (previous question plus the first sentence of the answer without markers), V3 (V1 gated by the confidence of the current question). **Approved: V1, V2 and V3 only.**
- **D-Q2** Margin of the gate of V3, **Approved: calibrated on the development part only.**
- **D-Q3** Extend the golden set to `v0.3-draft`: follow-ups to at least 24, at least 12 independent questions after an unrelated turn, at least 6 unanswerable questions with history, development and held-out parts fixed before measuring; authorship by the assistant with fictitious material and the owner's review (R-D5). **Approved**, fictitious data only; without it no improvement can be proved (n = 8).
- **D-Q4** The acceptance numbers of `design.md` D6 (including the latency allowance) stay **provisional** until a reproducible baseline is measured (task 1.5); the owner confirms them then.
- **D-Q5** **Approved**: the default stays `none` (current behaviour); changing it is a later owner decision after the report.
- **D-Q6** **Approved**: one new setting `CHAT_RETRIEVAL_CONTEXT`, initially off ( values `none` or the chosen variant, documented in `.env.example`) in `core/config.py`. If the results are not conclusive the capability stays off and alternatives are presented without widening the scope.

## 0. Branch

- [x] 0.1 Step 0: create the branch `feature/rag-retrieval-quality` from `main` before any code (verify: `git branch --show-current`); merge only through a Pull Request
- [x] 0.2 The owner decides D-Q1 to D-Q6 and approves the artifacts; `openspec validate rag-retrieval-quality --strict` passes
- [ ] 0.3 Independent adversarial review of the planning artifacts (chat/RAG change); no open Blocker or Major (review FAIL F1-F13 fixed; short re-review pending)

## 1. Evaluation first (tests first)

- [x] 1.1 Failing tests for the new case kind and the extended tables of `cases.py` (`Kind`, `EXPECTED_TYPE`, `NEEDS_HISTORY`), the development and held-out split and the digest; run before the change and record the failing run in `reports/`
- [x] 1.2 Failing tests for the precision metric (kept chunks that contain an accepted passage; cases that kept none counted apart), the paired gained and lost list, the ranking-identity check for cases without history and the group-too-small flag; record the failing run
- [x] 1.3 Implement 1.1 and 1.2 in `backend/tests/evaluation/` without touching `app/`; the tests pass
- [x] 1.4 Extend the golden set to `v0.3-draft` (D-Q3), fictitious data, every accepted passage inside one chunk (the harness already checks it); owner review; the old cases are unchanged (PARTIAL: the owner review of the new cases is still pending)
- [ ] 1.5 Characterization: re-measure the **baseline** on the current revision and golden set with the real embedder in the disposable PostgreSQL (the command of `docs/development_guide.md`), twice, rankings identical; record the report and the machine details in `reports/`; D-Q4 closes here (partly done: the baseline arm is identical across four real runs; a separate twice-run report is pending)
- [ ] 1.6 Test that the evaluation makes zero model calls and leaves the ledger byte-identical

## 2. Retrieval (tests first)

- [x] 2.1 Failing unit tests of `RagService.prepare` with the fake embedder: the text embedded for a follow-up, the first turn unchanged, the capability off unchanged, the current question first and the context cut when long, and the previous turn taken only from the student's own conversation of the subject; record the failing run
- [ ] 2.2 Failing integration tests against the real database: denied cases (another student's conversation, another subject, not enrolled, withdrawn consent, deleted account) behave as today and read no history; a failed history read fails the turn; no relevant chunk still skips the model; exactly one generation call per answered turn; vector-search failure still 503; no new log line or stored row carries the context (not written yet; unit-level equivalents exist in test_rag_service_context.py)
- [ ] 2.3 Implement the contextual text and the order of the history read (`design.md` D1 to D3) and the setting of D-Q6; the tests of 2.1 and 2.2 pass (implemented and the tests of 2.1 pass; stays open because the tests of 2.2 are not written)
- [x] 2.4 Mutation checks (temporarily): read the history of another conversation, put the context first, skip the enrolment check before the read, log the context; each makes a test fail

## 3. Measurement

- [x] 3.1 Run the paired comparison (arms `none` and each variant of D-Q1) on the development part; choose the variant by the criteria of `design.md` D6 and record it; no tuning on the held-out part (protocol 2, 2026-12-10: no variant meets the dev criteria; V3 calibrates to 0.45)
- [ ] 3.2 Run the chosen variant once on the held-out part; record the report with the gained and lost cases, the precision, the refusals and the isolation result; every criterion is **met or not met**, with no reinterpretation **NOT RUN 2026-12-10: no variant met the dev criteria (see `reports/2026-12-10-results-and-recommendation.md`)**
- [x] 3.3 If a criterion fails: stop, report, and decide with the owner (blend of D2, another variant is a new decision); never lower a threshold after seeing the result Applied: stopped and reported; the capability stays off.

## 4. Verification

- [ ] 4.1 Step N: review and update the existing unit tests that depend on `prepare`, the history order or the settings
- [ ] 4.2 Step N+1: run the unit and integration suites and verify the database state before and after (no new row or column); `alembic check` clean; write the report in `reports/`
- [ ] 4.3 Step N+2: manual endpoint test with curl on the local stack (a follow-up and an independent question in one conversation, with the capability on and off); database state not touched beyond the test conversation; no real model call (fake or disabled provider)
- [ ] 4.4 Step N+3: not applicable to the interface (no frontend change); the committed Playwright suite stays green
- [ ] 4.5 Step N+4: documentation: `docs/development_guide.md` (how to run the comparison and the setting), `docs/technical-debt.md` (notes in TD-033, TD-062 and the new residual risks), `docs/api-spec.yml` and `docs/data-model.md` confirmed unchanged
- [ ] 4.6 Independent adversarial review (`adversarial-review` skill; chat/RAG): isolation of the history read, the order of the checks, privacy of the context, refusal path, truncation, the comparison itself; no open Blocker or Major
- [ ] 4.7 Final check of the MUST gates of `docs/base-standards.md` §9 after the last change: ruff, ruff format, mypy --strict, the suites, the three CI jobs; `openspec validate --all --strict`

## Workflow follow-up

- Archive with `/opsx:archive` after the adversarial review; the delta of `rag-chat` and the new capability are synced then.
- Changing the default of the setting is a separate owner decision after the report (D-Q5), not part of this change.

## Closure (2026-12-10): experiment closed without adoption

Owner decision. No box is ticked by the closure: an unchecked task above was **not done** and will not be done in this change.

| task | state at closure |
|---|---|
| 0.3 re-review of the planning | not done as such; the later implementation reviews did not repeat it |
| 1.4 golden set v0.3 | ticked, PARTIAL: the owner has not reviewed the new cases |
| 1.5 baseline twice, own report | not done (the baseline arm was identical in every run) |
| 1.6 test of zero model calls and untouched ledger | not done as written (model attempts are counted and tested; the ledger has no test) |
| 2.2 integration tests against the database | not written |
| 2.3 implementation | exists locally, not to be published; stays unchecked because of 2.2 |
| 3.2 held-out | not run, by the frozen rule |
| 4.1 to 4.5, 4.7 | not done (no manual endpoint test, no documentation of the feature or of the command, no final gate of a publication of the feature; the closure itself added only TD-091, TD-092 and lessons L67 to L69) |
| 4.6 adversarial review | done (final: FAIL on the harness; incremental: PASS WITH GAPS) but left unchecked: it did not review a publishable change |
