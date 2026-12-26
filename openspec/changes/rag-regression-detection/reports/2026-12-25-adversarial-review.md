# Adversarial review - rag-regression-detection, phase 1

- Date: 2026-12-25
- Reviewer: a separate clean-context agent (read and run only, no repository change, no provider call)
- First verdict: FAIL, no blocker, 4 major findings

## Findings and state

| Id | Finding | State |
|---|---|---|
| M1 | A repeated `case_id` or metric hid a lost answer and read `ok` | Fixed: such a file is unreadable; 2 tests, red first |
| M2 | A partial or poorly scored reference lets a run read `ok` | Fixed with a new rule approved by the owner: `incomplete`, the gap of the reference listed apart; tests red first |
| M3 | A newly answered case without a score reads `ok` | Fixed with a new rule approved by the owner: `incomplete`; test red first |
| M4 | The summary could hide a regression behind another run | Fixed: newest day of each series and every regression; 2 tests, red first |
| m4 | A null retrieval outcome read `ok` | Fixed: a gap (`incomplete`); 2 tests, red first |
| m5 | A leak in a case outside the set and the reference was ignored | Fixed: `regression`; test red first |
| m6 | A leak was dropped with an untrusted measurement | Fixed: kept; test, mutation checked |
| m7 | An unwritable reference exited 1, the code of `regression` | Fixed: refused (2); test red first |
| m2 | «Última ejecución» could be older than the figures | Fixed: «Ejecución del …» |
| m1 | Without a baseline the summary uses the newest run; only «Sin referencia» says so | Open, minor (the duplicate line is gone) |
| m3 | Chart notes cover regression and incomplete only | Open, minor: the specification asks for those two |
| m8 | The two-run proof accepts files that differ only in bytes, and a hand-written record | Open, minor: operator tool, reviewed through the pull request |
| m9 | A calibration is trusted beyond its shape | Open: no calibration is shipped; phase 2 adds the derivation check |
| m10 | Cases that only the run holds are not reported | Open, minor |

## Second pass (same reviewer, after the fixes)

**PASS WITH GAPS: no blocker or major finding is open.** M1 to M4 and m4 to m7 confirmed fixed. New minor
gaps, accepted in TD-121: a newly answered case scored 0 reads `ok`; a partial reference is only detected
against other stored runs; a metric that the whole reference lacks is not compared; the partial reference
itself still reads `reference`.
