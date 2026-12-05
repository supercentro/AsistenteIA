# Proposal

## Why

`student-learning-profile` added four closed explanation preferences that change the prompt of the chat. Its offline evaluation (fake model, golden set v0.2-draft) proves that the path without preferences is unchanged and that retrieval, attribution and isolation do not change with a preference; it says **nothing** about how a real model answers with each preference, because the fake model ignores its prompt. Decision Q8 and TD-087 (d) keep the capability blocked for any use outside development until that is measured. This change plans that measurement and nothing else.

## What Changes

- Plan a manual, free-tier, fictitious-data comparison of the real model with and without each of the four stored preferences, using the golden-set harness and the criterion of `student-learning-profile` design P10.5.
- Plan the minimal harness work it needs: allow `--force-preference` with the real model only under the existing manual flags and ledger (today the harness refuses it), a per-preference report, and the comparison against the run with nothing stored.
- Record the owner decisions E1 to E5 (approved 2026-12-04): staged execution starting offline, an exploratory margin of 10 points with no tolerance for critical indicators and an "inconclusive" state, at most six runs and about 270 estimated requests in an independent ledger, golden set v0.2-draft accepted provisionally, and one repeated baseline.
- Implement and validate only the offline part now: the harness change, a comparison tool, and a dry run with the real local embedder and the fake model.
- **Not in this change:** no real call, no Gemini key use and no spent request until the owner authorises the first real run separately; no change of the preference feature, its prompt sentences, its contract or its schema.

## Capabilities

### New Capabilities
- `preference-answer-evaluation`: how the effect of the stored explanation preferences on real-model answers is measured, judged against a stated criterion and reported, with fictitious data and a bounded request budget.

### Modified Capabilities
None. `student-explanation-preferences` and `rag-chat` are not changed; their behaviour is the object of the measurement.

## Impact

- **Scope and MVP**: stays inside the experimental slice approved for Feature 5 (switched off by default, fictitious data only); it adds no product feature.
- **Authorization and isolation**: none; the harness uses synthetic students and disposable databases and never a persistent one.
- **Personal data (GDPR)**: none; no real student, document or account. Reports contain no secrets; the key stays in the environment and out of the repository.
- **External services**: Gemini free tier, called only by an explicit manual run with `--allow-real-llm`, `--max-calls` and the owner-edited ledger; never in CI.
- **Contracts**: `docs/api-spec.yml` and `docs/data-model.md` do not change.
- **Blocks and dependencies**: needs the owner's decisions (see design) and the merged `student-learning-profile` code. Passing it does not lift the blocks of real students (R-D10, TD-003, TD-063, TD-064) and does not by itself switch the capability on.
