# Adversarial review (task 6.5)

- Date: 2026-12-26
- Reviewer: a separate subagent with a clean context (claude-sonnet-5-6), read only, no Docker, no provider
- Verdict on the reviewed code: **FAIL** (0 blockers, 2 major, minors)

| id | severity | finding | resolution |
|---|---|---|---|
| M1 | major | Two overlapping runs spend one authorisation (check and reservation apart) | the check is repeated with the reservation under an exclusive lock file of the ledger; settlement takes the same lock |
| M2 | major | Problems of the answers (repeated prompt, forbidden text, isolation) were ignored and the run read `complete` | the run stops before the judges: no result file, no verdict, `partial`, problems printed and recorded |
| 1 | minor | The chunker package mounted from the host was not in the fingerprint | its digest is part of the fingerprint |
| 2 | minor | Images identified by id but run by tag | stages run by id |
| 3 | minor | Spent requests under-reported in `run.json` after a crash; an old answers report could be counted again | the output reports what the stage ledgers record; a report must have been written by this attempt |
| 4 | minor | An unusable error classification failed the judge stage and cost a new authorisation | recorded as `unusable result (...)`, which is final |
| 5 | minor | A crashed retrieval comparison read as `regression` and could be accepted | only a printed result counts |
| 6 | minor | Spec said a failed call is recorded as absent; the pipeline writes no result | spec corrected |

Tests first: 8 new tests failed before the fixes (one of them only after the test itself was corrected: it had
passed because the authorisation was already used). One of those tests then caught a defect of the first fix (a
resume rewrites the answers report under the same name). After the fixes: 36 orchestrator tests pass, four runs
in a row.

The reviewer found sound: stage ledgers and ceilings, killed or crashed stages staying counted, `--plan` and
rehearsal sending nothing, secrets by name only, removal limited to the run's own resources, resume binding and
calibration refusals. It did not run integration, frontend or containers.

## Re-verification by the same reviewer

- Final verdict: **PASS WITH GAPS**. M1 and M2 fixed (its three probes repeated); no new blocker or major.
  It ran the 36 orchestrator tests, ruff and the unit suite (only the 7 known host failures); not mypy,
  integration, frontend or containers.
- Minor gaps it listed, and what was done: rehearsal evidence older than the fixes (rehearsed again, see the
  rehearsal report); TD-122 (3) stale (updated); a run stopped by an answer problem cannot be resumed
  (documented); lock file not ignored and a Docker warning on stderr would break the image id (both fixed).
