# Closing adversarial review (task 9.2), 2026-12-16

Reviewer: a separate subagent with a clean context, read-only, no tests run. Scope: the whole change at `a022138`. Verdict: **PASS WITH GAPS**. No open Blocker or Major.

Earlier findings (`2026-12-16-withdrawn-questions-review.md`): M1, M2, M3, m2 and m3 resolved; m1 resolved by reading (the mutation script matches the code and has not been run as a whole); Q1 recorded as TD-111 item 11, not decided.

Measurement: the reviewer judged it the worst case of the new query (50 attempts of 100 answers per document, all 100 questions published). Limits: documents per subject have no cap, so 10 and 50 are chosen sizes; the service is timed, not HTTP, with a warm cache and one user; the "no `500`" clause is not exercised at that size.

| # | Minor finding | Resolution |
|---|---|---|
| G1 | Task 8.2 ticked, but no lesson records the Major or the generated types and format not checked before pushing (`docs/base-standards.md` 9.8) | **Open**: task 8.2 unticked; the lessons need the owner's authorisation |
| G2 | The activation conditions of TD-111 were stale: the local stack at `6b37aee` does not contain this fix | Fixed in TD-111 |
| G3 | CI not complete at the reviewed head | See the pull request; CI must be green before the archive |
| G4 | The after-fix measurement script used `D` before defining it | Fixed; not run again |
| G5 | Task 6.1 lists switches among the curl cases and the curl run has no switch-off case | Noted here: the switch-off cases are covered by the integration tests only |
| G6 | Earlier reports were written before the measurement and the real-server run | Noted here: both were done afterwards (`2026-12-16-worst-case-after-fix.txt`, `2026-12-16-disposable-cases-after-fix.txt`), which closes M3 of the previous review and the "not repeated" lines of the fix report |

Noted, not edited (owner's instruction): `docs/base-standards.md` section 8 and `openspec/config.yaml` still say that the wording of `2026-12-v3` awaits approval and that the implementation needs authorisation; both contradict tasks 1.3 and 10.1.
