# Group 9: independent adversarial review (2026-12-27)

A separate subagent with a clean context, read-only, no provider call. It found no blocker and no path that
under-counts the ledger or sends more than was reserved. Initial verdict: **FAIL** (M1).

| # | Severity | Finding | Outcome |
|---|---|---|---|
| M1 | Major | The retry loop and its reservation had no test | Integration tests added (`test_evaluation_harness.py`); four mutations each make them fail |
| m1 | Minor | The diagnostic could read `reproducible` with no request sent | Fixed test first: such an attempt is `not_sent`, reading `incomplete` |
| m2 | Minor | A record that could not be written discarded a paid answer | Fixed test first: recording is best effort and says so |
| m3 | Minor | Retries can take the answers stage above the 50-call ceiling | Kept (N13: the margin); the guard comment and the guide say so; the reservation includes them |
| m4 | Minor | Some permanent transport errors count as passing | Accepted, TD-122 (13) |
| m5 | Minor | `incomplete` was not in the artifacts | Added to design decision 21 and the spec |
| m6 | Minor | A killed judge loses the records of the metric in flight | Accepted, TD-122 (13) |

The fixes were not reviewed again by the subagent: they are covered by the tests above.

Verdict after the fixes: **PASS WITH GAPS** (m4, m6 accepted).

## Focused re-review of the fixes (2026-12-27)

A second subagent with a clean context, read-only. M1 and m1 to m3 and m5 closed, m4 and m6 acceptably
accepted, both rehearsal defects fixed (the integration tests were read, not run). Verdict: **PASS WITH
GAPS**, with two new minor findings, both closed afterwards:

| # | Finding | Outcome |
|---|---|---|
| N1 | A failed diagnostic container was silent | Fixed test first: the exit code and the path of `diagnose.log` are printed |
| N2 | The property that shows the provider's error to the retry had no test | Unit tests added; removing the property makes them fail |

The fixes of N1 and N2 were not reviewed by a subagent: they are covered by those tests and by the gates.
This supersedes the sentence above about the first fixes not being reviewed again.
