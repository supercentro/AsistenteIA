# Final adversarial review of `rag-retrieval-quality` (2026-12-10)

Independent subagent, clean context, read-only (no Docker, suites or digest run by the reviewer). Verdict: **FAIL** (3 Major findings on the evaluation plus 1 on the task record). Production path (`prepare`, `retrieval_context.py`): no Blocker; off by default, order of checks, scoping, no-material rule and privacy of the built text hold.

| # | Severity | Finding | Verified by the implementer |
|---|---|---|---|
| 1 | Major | The V3 sweep was a no-op: `is_confident(minimum=V3_CONFIDENCE_SIMILARITY)` binds the default at definition time, so the command-line value never took effect; the four JSON reports have identical V3 cases | **Confirmed** (`retrieval_context.py:95-96`; `rag_service.py:182` calls without `minimum`) |
| 2 | Major | Isolation and model-call criteria are vacuous: `extra` goes only to the `none` arm, model calls hard-coded 0 | **Confirmed** (`context_comparison.py:467`, `:437`) |
| 3 | Major | Frozen-protocol digest of the command no longer matches (`2ed1fe2e…` vs `7b95584a…`) because `exclusive_database` was added after freezing; no protocol v2, command digest not in report headers | **Confirmed**; `design.md` digest matches |
| 4 | Major | Task 2.4 checked without recorded mutation evidence | **Fixed now**: `2026-12-10-mutation-checks.md` |
| 5 | Minor | `V3_CONFIDENCE_SIMILARITY=0.50` is not the tie-break value of D5 (0.45) and was never validly calibrated | Confirmed |
| 6 | Minor | Latency criterion unreliable (fixed arm order, V3 +1993 ms unexplained) | Confirmed in the reports |
| 7 | Minor | "Inconclusive" hides that precision fell 0.036-0.060 in every variant, V1/V2 lose 3 independent cases at Hit@1, and the baseline already passes 5 of 6 unanswerable-with-history questions | Confirmed in the dev tables |
| 8 | Minor | Multiple comparisons not corrected; dev and held-out share one author and corpus | Accepted (limits of the golden set) |
| 9 | Minor | Cleanup investigation's "no impact" leans on identical JSON, weak given #1; the lock covers one command only | Softened in the investigation report |
| 10 | Minor | No test covers `run_comparison` wiring; the V3 test checks argument validation only | Confirmed |
| 11 | Question | Concurrent double submit with the previous turn unsaved: the code treats it as a normal turn (no context) | Open, to confirm with the owner |

## Applied now (documentation only)
Corrections of the false claims in the results and investigation reports; task 3.1 unchecked as invalid for V3; task 1.4 marked partial; mutation evidence recorded.

## Not applied (needs the owner's authorisation, outside the current scope)
Fix `is_confident` to read the constant at call time (or pass it), per-arm isolation and model-call accounting, wiring tests, protocol v2 with the command digest in report headers, re-run of the dev sweep, short re-review.

## Archive
Not advisable. Tasks 0.3, 1.5, 1.6, 2.2, 3.1 and 4.1-4.7 are open.
