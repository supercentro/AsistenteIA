# Spike run and tool decision (tasks 5.3 and 5.4, not completed)

> Superseded on the third metric and the baseline budget: the metric is now reference answer coverage and the
> baseline needs 160 requests (`2026-12-22-baseline-go-no-go.md`). The gate results below stand as recorded.

- Date: 2026-12-22. Authorised by the owner: one run, at most 165 judge requests, failed ones included.
- Code label `de8f60a-wt-46be7b88d2`; judge `gemini-3.1-flash-lite`; `ragas` 0.4.4; no generator request.
- Evidence: `spike/run-20261222T145348Z-spike/` (report and trace), `judge-ledger.json`.

**Recommendation: do not adopt RAGAS yet (NO-GO for now). This is not a rejection: the gates that decide
it were not measured.** DeepEval is not triggered: design D4 asks for a failed gate.

## Consumption
20 of 165 requests (16 answered, three `503`, one read timeout). Tokens reported: 13 025 input, 2 209
output. The run stopped by itself after two failed requests in a row. No second run was made.

## Gates
| Gate | Result | Evidence |
|---|---|---|
| G1 install | Passed | Lock of the isolated project, `pip-audit` without findings (2026-12-21) |
| G2 counting | Passed | Trace 20 = gate 20 = ledger 20, failures included. The provider's own counter was not compared |
| G3 privacy | Passed offline; not observed during the real run | Offline: only the stand-in host. Real run: the transport of the judge client refuses other hosts; the process' network was not monitored |
| G4 Spanish | Not measured | No case completed both passes |
| G5 stability | Not measured | The second pass did not start |
| G6 discrimination | Not measured | The controls did not start |

## Metrics obtained (first pass, 4 of 10 cases; not a measure of quality)
| Case | Faithfulness | Answer relevancy | Factual correctness |
|---|---|---|---|
| ans-ia03 | 1.00 | 0.36 | not scored (503) |
| ans-ia04 | 1.00 | 0.88 | not scored (503) |
| ans-bd03 | 1.00 | 0.54 | 0.50 |
| ans-bd04 | 1.00 | not scored (503) | not scored (timeout) |

## What the real run showed
1. The API accepts the requests of the adapter (`v1beta`, structured output); Spanish outputs were
   well formed in the 16 answered requests. This answers the main unknown, not G4.
2. **Citation markers distort correctness.** In `ans-bd03` the footer was removed, but the inline `[3]`
   became the claim "the information comes from source [3]", judged unsupported. One of the two causes
   of its 0.50 (the other is a foreign-key sentence of the reference absent from the answer). 28 of 32
   answers carry such markers.
3. **Relevancy behaves as TD-118 (9) says:** 0.36 on `ans-ia03` for an on-topic generated question.
4. **The stop rule and the provider do not fit together.** With 4 failures in 20 requests (a small
   sample), a run of 148 would almost surely meet two in a row (about 1% chance of finishing, rough
   estimate), and a correctness score, which needs 4 requests, would come out about 4 times in 10:
   under G4's 9 of 10. Repeating the same run is unlikely to give a result.

## Options for a new attempt (each needs the owner's decision and a new ledger total)
- One retry per failed request with a wait, counted against the cap; stop after more failures in a row;
  resume instead of starting over. Changes the spec (one attempt, two failures) and the ceiling.
- Remove citation markers from the judged text, recorded in the metric settings.
- Run at another time of day, or with a paid tier (also ends the free-tier content use, TD-063).

## Baseline estimate
Unchanged: 224 requests with all references approved, plus whatever retries are decided.

## After this report (same day, no Gemini request)
The owner approved one retry with a wait, a stop after three failed calls with resume, and removing
citation markers for relevancy and correctness. Implemented and checked against the stand-in API only:
`2026-12-22-retry-resume-markers.md`. The run above cannot be resumed (it has no fingerprint) and its
figures are not comparable with later ones (the metric settings changed). The recommendation is unchanged.

## Update: second spike run

G1 to G6 passed. Results, limits and recommendation: `2026-12-22-spike-real-results.md`. The owner's decision is pending.

Owner, 2026-12-22: continue KAN-5 with the RAGAS baseline; no judge request until references and budget are reviewed. The correctness option is not chosen yet. State: `2026-12-22-baseline-go-no-go.md`.
