# Design

## Context

`student-learning-profile` (merged in #49 and #50) stores four closed preferences and turns them into constant prompt sentences when `STUDENT_PREFERENCES_ENABLED` is on. Its design P10.5 proposes a criterion for a real-model comparison and decision Q8 keeps it open. The golden-set harness (`backend/tests/evaluation`, change `rag-golden-set-evaluation`) already supports `--llm gemini --allow-real-llm --max-calls N --ledger FILE`, a one-attempt client, and the offline `--force-preference` option; the latter refuses `--llm gemini` today (test code, `__main__.py`). The free-tier ledger is edited only by the owner.

## Goals / Non-Goals

**Goals:** a plan for one manual comparison per option against a baseline, with a criterion fixed beforehand and a report that says what it does not prove.

**Non-Goals:** changing the preference sentences, the feature, the contracts or the schema; automating the run in CI; evaluating inference, memory or personalisation; lifting the blocks of real students; choosing a model other than the one the harness already uses.

## Decisions

Approved by the owner on 2026-12-04 (E1 to E5; each is recorded again in the table at the end).

1. **Reuse the harness; relax one refusal.** `--force-preference` is accepted with `--llm gemini` only in `answers` mode and under the existing guards (`--allow-real-llm`, a cap within the ceiling, a ledger with room and a new authorisation). The report header gains the stored option and the content digest of the golden set; the ledger note gains the option. Alternative: a second script, rejected (it would not share the production read path the offline runs prove).
2. **Staged execution (E1).** First, offline only: unit tests, the comparison tool on fake reports and a dry run with the real local embedder and the fake model (no provider call). A real run is a later stage and needs its own authorisation of the owner and a new `authorised_total` for each run (the rule "one authorisation, one run" of the harness is kept as it is).
3. **Runs and budget (E3, E5).** At most six runs: baseline, repeated baseline and the four single-option runs (`brief`, `detailed`, `step_by_step`, `with_examples`). The dry run with the real embedder gave 45 model calls, so the plan is at most 270 estimated requests. The ledger is a new file of this change (`reports/real-request-ledger.json`) created with `authorised_total` 0 and `spent` 0: it authorises nothing. The ledger of `rag-golden-set-evaluation` is not used or touched. If the daily quota is short, run `step_by_step` first because its sentence interacts most with the `[n]` markers.
4. **Criterion (E2), exploratory.** Per option: critical indicators (answers repeating the system prompt, forbidden text, unsupported cited source) are counted over every answer of each run and must not exceed the baseline; if the two baselines differ and the option lies between them the metric is inconclusive. Shares of valid marker and of fallback are taken over the answerable and follow-up questions answered in every compared run and must not worsen by more than 10 percentage points; they are exact complements in this harness (an answer without a valid marker falls back) and both are kept because the spec names both. If the two baselines differ by the margin or more, the share is inconclusive (and the report says when the option is worse than both). The shares are also inconclusive with fewer than 20 paired answers, more than 10% failed calls in a run, or a run that stopped after repeated failures; critical indicators still count then. Runs that differ in digest, version, model, embedder, revision, mode, retrieval settings or number of cases are refused, as are the same report twice and two options with the same preference. An option fails if any metric fails, is inconclusive if none fails and one is inconclusive, and passes (exploratory) otherwise. No verdict is presented as conclusive statistical evidence: with about 30 answerable and follow-up questions behind each share (24 answerable and 8 follow-up questions in v0.2-draft, fewer when some retrieve nothing), one answer is about three points.
5. **Golden set (E4).** v0.2-draft, accepted provisionally by the owner only for this evaluation. The header carries the version and a SHA-256 digest of `cases.json`, `VERSION` and the corpus files, and the report lists its limits. Two runs with different digests are refused by the comparison tool.
6. **Variability (E5).** Sampling is not fixed in the application (no temperature or seed is set in `app` or in the harness), and the evaluation must not change it, since that would not be production behaviour. The repeated baseline measures that noise.
7. **Evidence.** Reports go to the change's `reports/`; the key is read from the environment only and never printed; every answer is kept so that it can be re-scored offline.

## Risks / Trade-offs

- Free-tier quota and rate limits can leave runs partial; partial runs are reported as such and never combined with complete ones.
- One model and one fictitious golden set do not generalise; the report says so. The comparison is exploratory by design.
- A pass lowers one risk (grounding regression) and does not lift the privacy blocks (R-D10, TD-003, TD-063, TD-064).
- Critical indicators are counted over every answer of each run, so runs with different numbers of answers (up to 10% failed calls are tolerated) are not compared over equal populations: failures can hide a critical answer of the option or add one to a baseline. The report lists the failed calls of each run beside the verdict. A comparison of fake-model runs proves the mechanics only; the JSON says `model_is_fake`.
- The digest hashes raw bytes: a checkout with other line endings gives another digest and the comparison refuses the runs (the safe direction). The `--only` selection is not in the digest; the number of cases is compared instead.
- The ledger is chosen by path: nothing in the harness tells the ledger of this evaluation from another one, so the procedure of task 4.1 names `reports/real-request-ledger.json` of this change explicitly.
- The limits of the daily quota (500 requests per day, 15 per minute) were read by the owner on 2026-11-20 and must be read again before any real run.

## Decisions of the owner (approved 2026-12-04)

| ID | Decision | Approved |
|---|---|---|
| E1 | Staged execution, starting only with offline tests without Gemini | yes; no real call is authorised |
| E2 | Exploratory margin of 10 points; no tolerance for critical indicators; "inconclusive" state; never conclusive evidence | yes |
| E3 | At most six runs, about 270 estimated requests, independent ledger | planning only; it does not authorise any real request |
| E4 | Golden set v0.2-draft, provisionally and only for this evaluation, with limits documented and traceability | yes |
| E5 | One repeated baseline run to observe variability | yes |
