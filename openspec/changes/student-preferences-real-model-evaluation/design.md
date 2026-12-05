# Design

## Context

`student-learning-profile` (merged in #49 and #50) stores four closed preferences and turns them into constant prompt sentences when `STUDENT_PREFERENCES_ENABLED` is on. Its design P10.5 proposes a criterion for a real-model comparison and decision Q8 keeps it open. The golden-set harness (`backend/tests/evaluation`, change `rag-golden-set-evaluation`) already supports `--llm gemini --allow-real-llm --max-calls N --ledger FILE`, a one-attempt client, and the offline `--force-preference` option; the latter refuses `--llm gemini` today (test code, `__main__.py`). The free-tier ledger is edited only by the owner.

## Goals / Non-Goals

**Goals:** a plan for one manual comparison per option against a baseline, with a criterion fixed beforehand and a report that says what it does not prove.

**Non-Goals:** changing the preference sentences, the feature, the contracts or the schema; automating the run in CI; evaluating inference, memory or personalisation; lifting the blocks of real students; choosing a model other than the one the harness already uses.

## Decisions

1. **Reuse the harness; relax one refusal.** The only harness change planned is to allow `--force-preference` together with `--llm gemini` when `--allow-real-llm`, the cap and the ledger are all present. Alternative: a second script, rejected (it would not share the production read path the offline runs prove).
2. **Runs.** One baseline (nothing stored) plus four single-option runs (`brief`, `detailed`, `step_by_step`, `with_examples`); an optional fifth pair run is not planned. At 40 calls per run this is 200 calls, so the budget is the first owner decision. Alternative: fewer cases per run; rejected unless the owner prefers it, because a smaller sample weakens every share.
3. **Criterion.** That of `student-learning-profile` P10.5, with the margin chosen by the owner (5 points proposed), judged per option and never averaged. Counting rules for "valid marker", "fallback", "unsupported source", "forbidden mention" and "prompt leak" reuse the harness definitions; the report lists them.
4. **Variability.** A real model can vary between identical runs. The plan includes one repeated baseline run to estimate that noise, if the budget allows; otherwise the report states that the margin was not calibrated against noise.
5. **Evidence.** Reports go to the change's `reports/` with the ledger entry; the key is read from the environment only and never printed.

## Risks / Trade-offs

- Free-tier quota and rate limits can leave runs partial; partial runs are reported as such and never combined with complete ones.
- One model and one fictitious golden set do not generalise; the report says so.
- A pass lowers one risk (grounding regression) and does not lift the privacy blocks.

## Decisions that need the owner (before any real call)

| ID | Decision | Proposed |
|---|---|---|
| E1 | Authorise the manual free-tier run on fictitious data | pending |
| E2 | Margin of the criterion | 5 percentage points |
| E3 | Request budget (`authorised_total` of the ledger) and number of runs | 200 calls for five runs; owner reads the daily usage first |
| E4 | Golden-set version to use | the current one (v0.2-draft) unless the owner approves another |
| E5 | One repeated baseline run to estimate noise | yes if the budget allows |
