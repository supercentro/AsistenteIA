# Adversarial review (task 11.2)

Independent subagent, clean context, read-only; no provider call.

## First pass: FAIL (0 blocker, 3 major)

| # | Finding | Outcome |
|---|---|---|
| 1 major | Authorisation, ledger and plan wiring of `score.py` untested | tests added |
| 2 major | Gates reported failed when nothing was measured | fixed |
| 3 major | Resume kept rejected requests (401, 403, 404) as final | fixed, also for RAGAS (TD-118 (15)) |
| 4 | Further guards without a test | tests added |
| 5 | E5 failed at exactly the threshold | fixed |
| 6 | Labels and controls not bound to the answers | plan pins source digest and 32 cases |
| 7 | `ans-hi09`, `follow-05`, `ans-bd02` introduce more than one error | rewritten, approved by the owner |
| 8 | A failed trial could serve as baseline | fixed |
| 9 | Offline file check too narrow | widened |
| 10 | Smaller mismatches | fixed |

## Second pass: PASS WITH GAPS (0 blocker, 0 major)

| # | Minor finding | Outcome |
|---|---|---|
| 1 | Resume label ignored the adapter | guide fixed |
| 2 | RAGAS behaviour change not documented | design and TD-118 updated |
| 3 | "Too few pairs" untested | test added |
| 4 | E6 could read failed for a control without a score | fixed, spec scenario added |
| 5 | Results file stale | regenerated, spec updated |
| 6 | Input digest is not recomputed from the answers | recorded in TD-119 |

The fixes of the second pass were not reviewed again. No open blocker or major finding.

Finding 7: see `2026-12-23-controls-approval.md`.
