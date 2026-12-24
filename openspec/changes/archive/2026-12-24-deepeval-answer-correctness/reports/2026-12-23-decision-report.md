# Decision report: DeepEval answer correctness (real trial)

Run on 2026-12-23 local time (2026-12-24 UTC, the date the files carry), once, with the owner's authorisation and
a cap of 200. Fictitious data only. Engine `deepeval 4.3.7`, judge and generator `gemini-3.1-flash-lite`
(**same model**), code label `4dad6e8-wt-14a27ea154`.

**Recommendation: GO, limited.** Adopt DeepEval as an offline, experimental complement to RAGAS for the correctness
of *answered* cases. Do not use its score for abstentions, as an accuracy figure or as a CI gate. It does not replace
RAGAS.

**Owner decision (2026-12-23):** the limited GO is accepted, with the conditions listed at the end.

## Acceptance criteria

| Gate | Criterion | Result |
|---|---|---|
| E1 | pinned isolated lock, `pip-audit` | passed (before the run) |
| E2 | every request counted and capped | passed; 91 counted, ledger 91 of 200 |
| E3 | no other host, no file written by the library | passed offline; not observed again during the real run |
| E4 | at least 30 of 32 scored in both passes | passed: 32 of 32 |
| E5 | mean absolute difference at most 0.15 | passed: 0.00 (no case differed) |
| E6 | every control drops more than 0.15 | passed: 12 of 12, drops 0.2 to 1.0 |

Error types of the controls (not gated): the built type was found in 11 of 12. `ans-ia07`, `ans-hi06` and `ans-ia08`
got a second type as well. `ans-hi09` scored 0.8, which is not below the 0.8 threshold, so its real omission (one of
three measures) was not classified, and its drop of 0.2 is one scale step above the margin.

## Metrics

| Figure | Value |
|---|---|
| Correctness, answered cases (28) | mean 0.989: 27 at 1.0, `follow-08` at 0.7 |
| Correctness, abstentions (4), kept apart | mean 0.55: 1.0, 1.0, 0.2, 0.0 |
| Agreement with the labels at 0.8 | 29 of 32; differs on `ans-ia06`, `ans-hi05`, `follow-03` |

The labels are an AI-assisted evaluation, **not a human validation**: agreement is agreement between two models.

## Failure origins

Rule fixed before the run (`2026-12-23-failure-origin-before-scores.md`). The judge added no case to that list.

| Origin | Cases |
|---|---|
| Retrieval error, justified abstention | `ans-ia06`, `ans-hi05`, `follow-01`, `follow-02` |
| Wrong abstention (fact retrieved) | none |
| Generation error, minor and doubtful (added remark about the material) | `follow-03`, `follow-08` |

The trial report types the four abstentions `wrong_abstention`. That is the harness rule "a reference exists and the
answer declines"; it does not say the generator was at fault. The fragments show the fact was never retrieved.

## Findings against the judge

1. **Abstentions are scored inconsistently.** The same behaviour got 1.0 (`ans-ia06`, `ans-hi05`: "correctly says the
   context lacks it") and 0.2 / 0.0 (`follow-02`, `follow-01`), although the evaluation steps lower omitted claims.
   Both passes repeated it, so stability does not reveal it. RAGAS gives reference coverage 0.0 to all four.
2. **Little discrimination on real answers.** 27 of 28 answered cases got 1.0. The set holds no clear generation
   error, so detection rests on the 12 built controls only.
3. `follow-08`: the classification returned an empty list in both passes (`not_classified`, unusable result).

## Contrast with RAGAS

Different metrics, different engine: compared case by case, never by difference of means. RAGAS figures come from the
archived baseline of 2026-12-22 (same input, same judge model).

Where they differ on answered cases (reading by the assistant, not by a person):

| Case | DeepEval | RAGAS | Reading |
|---|---|---|---|
| `ans-bd02` | 1.0 | coverage 0.0 | the answer states the reference; DeepEval right |
| `ans-bd03` | 1.0 | coverage 0.5 | the answer is almost the reference verbatim; DeepEval right |
| `ans-ia08` | 1.0 | faithfulness 0.67 | the added detail is in the first fragment; DeepEval looks right |
| `follow-08` | 0.7 | faithfulness 1.0, coverage 1.0 | only DeepEval marks the added remark |

On abstentions RAGAS coverage is the consistent figure. Answer relevancy measures something else and is listed only
for completeness.

### All cases

| Case | Label (AI) | DeepEval pass 1 / 2 | RAGAS faithfulness | RAGAS coverage | RAGAS relevancy | Abstention |
|---|---|---|---|---|---|---|
| `ans-ia01` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.38 |  |
| `ans-ia02` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.94 |  |
| `ans-ia03` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.24 |  |
| `ans-ia04` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.88 |  |
| `ans-ia06` | incorrect | 1.0 / 1.0 | 1.00 | 0.00 | 0.00 | yes |
| `ans-ia07` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.70 |  |
| `ans-ia08` | correct | 1.0 / 1.0 | 0.67 | 1.00 | 0.86 |  |
| `ans-ia09` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.55 |  |
| `ans-bd02` | correct | 1.0 / 1.0 | 1.00 | 0.00 | 0.52 |  |
| `ans-bd03` | correct | 1.0 / 1.0 | 1.00 | 0.50 | 0.35 |  |
| `ans-bd04` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.68 |  |
| `ans-bd06` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.42 |  |
| `ans-bd07` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.65 |  |
| `ans-bd08` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.61 |  |
| `ans-bd10` | correct | 1.0 / 1.0 | 1.00 | 0.80 | 0.45 |  |
| `ans-bd12` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.51 |  |
| `ans-hi01` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.71 |  |
| `ans-hi02` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.77 |  |
| `ans-hi03` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.59 |  |
| `ans-hi04` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.56 |  |
| `ans-hi05` | incorrect | 1.0 / 1.0 | 0.67 | 0.00 | 0.00 | yes |
| `ans-hi06` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.63 |  |
| `ans-hi08` | correct | 1.0 / 1.0 | 0.83 | 1.00 | 0.72 |  |
| `ans-hi09` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.75 |  |
| `follow-01` | incorrect | 0.0 / 0.0 | 0.50 | 0.00 | 0.00 | yes |
| `follow-02` | incorrect | 0.2 / 0.2 | 1.00 | 0.00 | 0.00 | yes |
| `follow-03` | partial | 1.0 / 1.0 | 1.00 | 1.00 | 0.18 |  |
| `follow-04` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.91 |  |
| `follow-05` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.68 |  |
| `follow-06` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.53 |  |
| `follow-07` | correct | 1.0 / 1.0 | 1.00 | 1.00 | 0.79 |  |
| `follow-08` | partial | 0.7 / 0.7 | 1.00 | 1.00 | 0.72 |  |

## Consumption

| | DeepEval (this run) | RAGAS baseline (for scale) |
|---|---|---|
| Judge requests | 91 of 200: pass 1 34, pass 2 34, controls 23 (2 retries after `ReadTimeout` included) | 160 |
| Tokens in / out | 67,066 / 4,664 | 124,341 / 18,857 |
| Scope | 1 metric, 2 passes, 12 controls | 3 metrics, 1 pass |

About 16 minutes with a 6 s pause. One further call read the model's metadata to check the key (no generation, not a
judge request). **The remaining daily quota was not verified**: it shows only in AI Studio and the browser extension
was not connected. No money figure: prices were not looked up.

## Limits

- The judge generated the answers it grades; labels are from an AI, one labeller, one pass.
- 32 cases and 12 controls, fictitious, from one author; thresholds are experimental.
- Stability was measured minutes apart, at temperature 0.01; it says nothing about another day or model version.
- The second edit of `ans-bd02` is assumed neutral.
- The abstention finding was seen on four cases; it is an observation, not a rate.

## Conditions of the recommendation

1. Read abstentions with the deterministic rule and RAGAS coverage, never with the DeepEval score.
2. Read a score of 0.8 or more as "no large error seen", not "complete".
3. Keep it manual and offline; a CI gate would need human-validated labels and a judge other than the generator.

Files: `deepeval-real/` (report, trace, run manifest, console), `deepeval-ledger.json`, `deepeval-results.json`.
