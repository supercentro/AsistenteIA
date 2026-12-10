# Contextual retrieval comparison: dev part

Offline, fake model, no ledger. Counted in cases at top-k 5 and threshold 0.3.

| item | value |
|---|---|
| date | 2026-12-10T12:49:26.006024+00:00 |
| revision | e7a52ca-wip-p2 |
| part | dev |
| golden_set_version | v0.3-draft |
| golden_set_digest | a7330da05da82b1afd80f23f9a3aecb9d79c78530a160db378a83276f4e89c8e |
| embedder | local |
| torch | 2.15.0+cpu |
| torch_threads | 16 |
| top_k | 5 |
| threshold | 0.3 |
| v3_similarity | 0.6 |
| cases | 108 |
| command_sha256 | 4c4f69ac050d3ab9fe44725997308682cb737de1c65aa028953e050233d7f2e7 |
| protocol | 2 |

## follow_up

| arm | n | Hit@1 | Hit@5 | MRR | precision | kept nothing | passed threshold |
|---|---|---|---|---|---|---|---|
| none | 16 | 0.375 | 0.750 | 0.521 | 0.285 | 2 | 14 |
| v1 | 16 | 0.500 | 0.875 | 0.677 | 0.249 | 1 | 15 |
| v2 | 16 | 0.438 | 0.875 | 0.646 | 0.225 | 0 | 16 |
| v3 | 16 | 0.500 | 0.875 | 0.661 | 0.249 | 1 | 15 |

## independent

| arm | n | Hit@1 | Hit@5 | MRR | precision | kept nothing | passed threshold |
|---|---|---|---|---|---|---|---|
| none | 8 | 0.875 | 1.000 | 0.938 | 0.317 | 0 | 8 |
| v1 | 8 | 0.500 | 1.000 | 0.750 | 0.254 | 0 | 8 |
| v2 | 8 | 0.500 | 1.000 | 0.729 | 0.223 | 0 | 8 |
| v3 | 8 | 0.750 | 1.000 | 0.875 | 0.254 | 0 | 8 |

## unanswerable

| arm | n | Hit@1 | Hit@5 | MRR | precision | kept nothing | passed threshold |
|---|---|---|---|---|---|---|---|
| none | 6 | 0.000 | 0.000 | 0.000 | 0.000 | 1 | 5 |
| v1 | 6 | 0.000 | 0.000 | 0.000 | 0.000 | 1 | 5 |
| v2 | 6 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 6 |
| v3 | 6 | 0.000 | 0.000 | 0.000 | 0.000 | 1 | 5 |

## limits

| arm | n | Hit@1 | Hit@5 | MRR | precision | kept nothing | passed threshold |
|---|---|---|---|---|---|---|---|
| none | 10 | 0.500 | 0.600 | 0.550 | 0.293 | 3 | 7 |
| v1 | 10 | 0.500 | 0.600 | 0.550 | 0.173 | 2 | 8 |
| v2 | 10 | 0.400 | 0.600 | 0.500 | 0.133 | 1 | 9 |
| v3 | 10 | 0.500 | 0.600 | 0.550 | 0.173 | 2 | 8 |

## Paired against `none`

| arm | follow-ups +/- at 5 | p | at 1 +/- | independent lost at 5 / at 1 | refusals passing | latency delta ms |
|---|---|---|---|---|---|---|
| v1 | +2 / -0 | 0.2500 | +3 / -1 | 0 / 3 | 5 | 24.5 |
| v2 | +2 / -0 | 0.2500 | +3 / -2 | 0 / 3 | 6 | 38.4 |
| v3 | +2 / -0 | 0.2500 | +3 / -1 | 0 / 1 | 5 | 531.4 |

## Criteria of `v1` (dev)

| criterion | result | detail |
|---|---|---|
| follow_up_hit5_gain | NOT met | gained 2, lost 0, net 2 (needs 3), p=0.2500 |
| follow_up_hit1_not_worse | met | gained 3, lost 1 |
| follow_up_precision | NOT met | 0.24888888888888888 against 0.2845238095238095 (allowed drop 0.03) |
| no_history_identical | met | ranking by file and chunk index |
| independent_not_worse | NOT met | lost at 5: 0, lost at 1: 3 (at most 1 each) |
| refusals_not_worse | met | passing the threshold 5 against 5 |
| isolation | met | 0 violations |
| no_model_calls | met | 0 calls |
| latency | met | median +24.5 ms (allowed 30.0) |

Gate: **not met**

## Criteria of `v2` (dev)

| criterion | result | detail |
|---|---|---|
| follow_up_hit5_gain | NOT met | gained 2, lost 0, net 2 (needs 3), p=0.2500 |
| follow_up_hit1_not_worse | met | gained 3, lost 2 |
| follow_up_precision | NOT met | 0.225 against 0.2845238095238095 (allowed drop 0.03) |
| no_history_identical | met | ranking by file and chunk index |
| independent_not_worse | NOT met | lost at 5: 0, lost at 1: 3 (at most 1 each) |
| refusals_not_worse | met | passing the threshold 6 against 5 |
| isolation | met | 0 violations |
| no_model_calls | met | 0 calls |
| latency | NOT met | median +38.4 ms (allowed 30.0) |

Gate: **not met**

## Criteria of `v3` (dev)

| criterion | result | detail |
|---|---|---|
| follow_up_hit5_gain | NOT met | gained 2, lost 0, net 2 (needs 3), p=0.2500 |
| follow_up_hit1_not_worse | met | gained 3, lost 1 |
| follow_up_precision | NOT met | 0.24888888888888888 against 0.2845238095238095 (allowed drop 0.03) |
| no_history_identical | met | ranking by file and chunk index |
| independent_not_worse | met | lost at 5: 0, lost at 1: 1 (at most 1 each) |
| refusals_not_worse | met | passing the threshold 5 against 5 |
| isolation | met | 0 violations |
| no_model_calls | met | 0 calls |
| latency | NOT met | median +531.4 ms (allowed 30.0) |

Gate: **not met**

## Unanswerable questions with a history: best similarity

| arm | mean | median | max |
|---|---|---|---|
| none | 0.444 | 0.421 | 0.631 |
| v1 | 0.447 | 0.434 | 0.609 |
| v2 | 0.469 | 0.445 | 0.622 |
| v3 | 0.451 | 0.434 | 0.631 |

## Cases whose rank changed against `none`

- `v1`: follow-01, follow-04, follow-07, ctx-fu-01, ctx-fu-13, ctx-fu-21, ctx-fu-25, ctx-ind-01, ctx-ind-11, ctx-ind-16
- `v2`: follow-01, follow-03, follow-04, follow-07, follow-08, ctx-fu-01, ctx-fu-13, ctx-fu-21, ctx-fu-25, ctx-ind-01, ctx-ind-02, ctx-ind-11, ctx-ind-16
- `v3`: follow-01, follow-04, follow-07, ctx-fu-13, ctx-fu-21, ctx-fu-25, ctx-ind-11
