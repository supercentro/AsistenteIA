# Step 7.7 - Independent adversarial review

- Date: 2026-12-22. Reviewer: a separate subagent with no context of the implementation (Claude Code).
- Scope: the uncommitted change on `feature/rag-evaluation-framework` (base `de8f60a`). No real
  provider call; the reviewer changed no file (checksums of the 59 files equal before and after).
- **Verdict of the review: FAIL** (1 blocker, 7 major). Task 7.7 stays open until a second review.
- Reviewer's answer on the spike in that state: do not run it.

## Findings and state after the fixes (not yet re-reviewed)

| # | Severity | Finding | State |
|---|---|---|---|
| 1 | Blocker | Empty judge output reported as a 0.0 score | Fixed: `judge/checks.py` checks every intermediate output |
| 2 | Major | Requests had no timeout | Fixed: 60 s; a request without timeout is refused by the transport |
| 3 | Major | The judge called API `v1`, the product uses `v1beta` | Fixed: `v1beta`, asserted offline. That the real API accepts the requests is still unverified |
| 4 | Major | 4 requests per metric on invalid output; no stop | Fixed: one attempt; 4 metrics in a row without result close the gate |
| 5 | Major | A run without approved references could use the authorisation | Fixed: `judge/preflight.py`; re-export step documented |
| 6 | Major | Provider or cap stops reported as failed gates | Fixed: "not measured" (`passed: null`) |
| 7 | Major | Archived answers carry a source footer that the judge cannot verify | Fixed (owner decision): removed from the judged text only; 16 of 32 answers (the review counted 18) |
| 8 | Minor | `max_output_tokens` reported but not sent | Fixed, asserted offline |
| 9 | Minor | Short or odd verdict lists accepted | Fixed with finding 1 |
| 10 | Minor | Weak controls; no injection case; G6 passes on any lower value | Fixed in part (owner decision): `follow-02` -> `follow-05`, `ans-ia06` (also an abstention) -> `ans-ia04`, G6 needs a drop over 0.15. No injection case: not added |
| 11 | Minor | Documented spike command did not work | Fixed |
| 12 | Minor | Spike not diagnosable, outputs overwritten | Fixed: per-case requests, `trace.json`, one directory per run, write check before the reservation |
| 13 | Minor | The adapter had no test | Partly: `verify_offline.py` now asserts and returns 1 on failure; it is still run by hand (TD-118) |
| 14 | Question | Abstentions averaged with answers | Fixed (owner decision): fixed opening-sentence rule, reported apart (4 of 32) |
| - | Minor | Cap not held to the ceiling; exit 0 with nothing scored | Fixed |

## Verification of the fixes
Failing run before the implementation: collection errors `No module named 'tests.evaluation.judge.preflight'`
(and `checks`). After: unit suite 3096 passed, 11 skipped, 1 xfailed; `mypy --strict app tests` and `ruff`
clean; `verify_offline.py` all checks passed; `score.py` on a local stand-in: 148 requests, refusals
without references, over the ceiling and with an unwritable output. The integration suite was not run
again: no file it imports for the product changed.
