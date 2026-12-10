# Results of the offline comparison (dev part, protocol 2) and recommendation

Date 2026-12-10. Revision `e7a52ca` + working tree (nothing committed). Real local embedder, disposable PostgreSQL, one run at a time, forbidden model, no ledger, no Gemini. Protocol: `frozen-protocol.md` version 2 (command SHA-256 `4c4f69ac…`, recorded in every report). Reports: `2026-12-10-context-dev-e7a52ca-wip-p2-v3sim{0.45,0.5,0.55,0.6}.md/.json`, no problems listed. Dev part: 16 follow-ups, 8 independent, 6 unanswerable with history (`limits` reported apart).

This replaces the protocol 1 text, whose V3 sweep was invalid (all four runs at 0.50) and whose isolation and model-call lines could not fail. Protocol 1 reports are kept as superseded evidence; their `none`, V1, V2 and V3-at-0.50 cases are identical to the protocol 2 ones (0 differences at 0.50).

## Metrics

| arm | follow-up Hit@1 | follow-up Hit@5 (gained/lost) | follow-up precision | independent Hit@1 (lost) | refusals passing threshold (of 6) | gate criteria not met |
|---|---|---|---|---|---|---|
| none | 0.375 | 0.750 | 0.285 | 0.875 | 5 | - |
| v1 | 0.500 | 0.875 (+2/-0) | 0.249 | 0.500 (3) | 5 | gain, precision, independent, latency |
| v2 | 0.438 | 0.875 (+2/-0) | 0.225 | 0.500 (3) | 6 | gain, precision, independent, latency |
| v3 0.45 | 0.500 | 0.875 (+2/-0) | 0.293 | 0.750 (1) | 5 | gain, latency |
| v3 0.50 | 0.500 | 0.875 (+2/-0) | 0.249 | 0.750 (1) | 5 | gain, precision, latency |
| v3 0.55 | 0.500 | 0.875 (+2/-0) | 0.249 | 0.750 (1) | 5 | gain, precision, latency |
| v3 0.60 | 0.500 | 0.875 (+2/-0) | 0.249 | 0.750 (1) | 5 | gain, precision, latency |

Independent Hit@5 is 1.000 in every arm. Isolation: 0 violations and 0 model attempts in every arm (criteria that can now fail). No-history rankings identical to the baseline. Between grid points only V3 changes (6, 8 and 11 cases differ from 0.45).

## Frozen rules applied

- **V3 constant (D5):** every grid value gives net +2 with at most 1 lost independent case, so the tie goes to the lowest value: **0.45**. The code constant is 0.50 and its comment "calibrated" is false; production code was not edited (out of scope).
- **Selection (D1):** no variant meets the development criteria. Net gain is +2 of a required +3 for every variant (p = 0.25).
- **Held-out: NOT run.** `CHAT_RETRIEVAL_CONTEXT` stays `none`. No criterion or threshold was changed.

## Reading

- V3 at 0.45 is the closest: it meets every criterion except the gain (one case short) and latency, and its precision does not drop. This was seen after sweeping four constants on 16 cases, so it is a hypothesis, not evidence of an improvement.
- V1 and V2 lose 3 independent questions at Hit@1 and lose precision: not candidates.
- The baseline already lets 5 of 6 unanswerable questions with history pass the threshold; this is a weakness of today's behaviour, not caused by the variants.
- Latency is not reliable (fixed arm order, warm-up; V1 +49 ms, V2 +165 ms, V3 +440 to +530 ms). V3 does a second embed and search on low-confidence questions, so some cost is expected, but the size is unmeasured. The criterion stays as frozen and counts as not met.

## Residual findings

- Tests do not run `_measure`/`run_comparison` end to end; `command_sha256` covers only the comparison command.
- Latent: `is_confident` binds its default at import (harmless today; fix with any change that adopts V3 or makes the constant configurable); not yet in `docs/technical-debt.md`.
- One author and one corpus for dev and held-out; owner review of the new cases pending.
- Open tasks: 0.3, 1.5, 1.6, 2.2, 2.3, 4.1-4.7. Archive not advisable.

## Recommendation

**NO-GO** to activate or publish a variant. **GO** to continue only with a new owner decision, for example: (a) close the change with the switch off and keep the harness; (b) a larger development sample, defined before measuring, to test the V3 0.45 hypothesis (the golden set was not to be widened in this task); (c) fix the latency measurement first.
