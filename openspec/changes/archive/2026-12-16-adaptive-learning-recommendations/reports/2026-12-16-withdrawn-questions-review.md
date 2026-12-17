# Independent adversarial review of the fix (2026-12-16)

Reviewer: a separate subagent with a clean context, read-only, no tests run. Scope: commit `fbf163b`. Verdict: **FAIL**. F1 of the focused review could not be refuted (resolved); F2 resolved except the generated types.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| M1 | Major | `api.generated.ts` not regenerated; the CI gate would fail | Fixed in `6ab4dc3`; CI `frontend` passes |
| M2 | Major | `strings.es.ts` not in Prettier format | Fixed in `6ab4dc3`; CI `frontend` passes |
| M3 | Major for the archive | Worst-case measurement not repeated with the new join | **Open** (task 2.9). TD-111 and the development guide now say the figures predate the join |
| m1 | Minor | The mutation script was stale | Updated in `6ab4dc3`; the updated script has not been run |
| m2 | Minor | The development guide did not state the published-only condition | Fixed in `6ab4dc3` |
| m3 | Minor | Task 3.5 unchecked | Ticked after CI passed |
| Q1 | Question | The cumulative panel of the history can still suggest reinforcing a fully withdrawn topic, and its text does not say that withdrawn questions still count | Owner decision; the spec allows the difference |

Not covered by the tests (reviewer): an edit through the teacher API followed by republication, and withdrawal through that API instead of SQL.

The corrections of `6ab4dc3` were not reviewed again; CI is their evidence.
