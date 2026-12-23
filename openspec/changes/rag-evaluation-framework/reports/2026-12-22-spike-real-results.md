# Spike 2: REAL evaluation (provider judge), results and recommendation

Date: 2026-12-22. Judge `gemini-3.1-flash-lite` (the generator model), `ragas` 0.4.4, code label
`de8f60a-wt-daf7c7e7bf`. Run `spike/run-20261222T191014Z-spike/`: `run.json` says `provider`, the report says
`real judge (provider API)`. Owner authorisation: at most 200 requests, `authorised_total` 220.

## Gates
| Gate | Result | Evidence and limit |
|---|---|---|
| G1 install | Passed | Locked isolated project, `pip-audit` of 2026-12-21; lock unchanged, audit not repeated |
| G2 counting | Passed | 150 requests in ledger, report and trace; refusal at the cap verified on the stand-in (not reached here) |
| G3 privacy | Passed | Only host allowed by the transport; hosts observed verified offline, not captured in this run |
| G4 Spanish | Passed | Faithfulness 10/10, relevancy 9/10 (pass 1) and 10/10, correctness 10/10 |
| G5 stability | Passed | Mean absolute difference 0.0 on the three metrics; judge output identical in 29 of 30 pairs, at temperature 0.01 |
| G6 discrimination | Passed | The 4 unfaithful controls fell from 1.0 to 0.0 (gross contradictions only) |

## Consumption
Generator 0. Judge 150 of 200: 148 planned (7 per case and pass, plus 2 per control) and 2 retries.
3 requests timed out: one metric lost (`follow-05` relevancy, pass 1), one recovered on retry.
Tokens: 116,537 input, 24,452 output. Ledger: `spent` 170 of 220.

## Scores (means of the answered cases)
| Metric | Pass 1 | Pass 2 |
|---|---|---|
| Faithfulness | 0.983 (10) | 0.983 (10) |
| Answer relevancy | 0.615 (9) | 0.622 (10) |
| Factual correctness | 0.551 (10) | 0.551 (10) |

## What the gates do not catch
No gate checks that correctness or relevancy mean what their names say.
- **Factual correctness is not usable as configured.** The reference claims are found in the answer in 9 of 10
  cases (`ans-bd03`: 1 of 2), yet the score is pulled down by answer claims the short reference does not state.
  `ans-hi08` says what its reference says and scores 0.0: the reference does not name "franquismo", so all 5
  answer claims are rejected. `follow-08` repeats its reference and scores 0.25 for naming the constitution and
  for one extra sentence.
- **Answer relevancy** compares a question guessed from the answer with the original: answers that reply to the
  question score from 0.24 to 0.88. It can show a change of a case between runs, not that an answer is bad.
- **Faithfulness** gave 1.0 to 9 of 10 originals: it detects contradictions; subtle errors were not tried.

## Recommendation
**GO to adopt RAGAS, restricted:** all six gates pass, the condition of design D4; DeepEval is not needed.
- Faithfulness: usable as an indicative figure.
- Answer relevancy: informative only, compared with itself.
- Factual correctness: **NO-GO** as configured. Do not publish it as correctness.

**The baseline is not ready.** It needs: the owner's decision on correctness (complete references, or measure
only whether the reference claims appear in the answer, or drop the metric), approval of the 22 pending
references, and a new authorisation (estimate 224 requests, ceiling 250).
