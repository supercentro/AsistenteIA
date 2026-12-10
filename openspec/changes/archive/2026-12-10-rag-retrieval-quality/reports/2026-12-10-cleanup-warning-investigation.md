# Investigation: "cleanup left 4 synthetic rows behind" (run V3 = 0.60, dev part)

Date 2026-12-10. Scope: harness isolation and cleanup only. No new comparison, no change of variants, golden set, thresholds or protocol.

## Cause (confirmed by reproduction)

Two comparison runs overlapped on the same disposable database. The report timestamps of the 0.55 and 0.60 runs are 0.25 s apart (04:13:08.65 and 04:13:08.90), while the script is sequential: a second copy of `run_dev.sh` was alive (the earlier attempt whose monitors were abandoned). With `--create-schema`, the run that finds an empty database builds the schema and drops it when it ends. The other run then found its tables gone: its cleanup deletes failed, and the harness reported 4 failed deletes. The rows were never persistent: the whole schema had been dropped, in a container that no longer exists.

Reproduced with the fake embedder, two runs started 6 s apart: the second fails with `relation "users" does not exist`. Offsets of 0 s and 10 s did not collide. The exact cleanup variant of the failure depends on timing and was not reproduced; the mechanism (schema dropped under a live run) is the same.

## Impact on the earlier results: none found

- The four JSON reports hold 108 cases per arm. Compared case by case (rank, kept, kept chunks, precision, denied flag, best similarity), `none`, `v1`, `v2` and `v3` are identical in all four reports: 0 differing cases in 12 comparisons. A schema dropped or shared mid-run would have raised or changed something.
- Each run used its own random run id; the search is scoped by subject and acting student, so the two runs could not read each other's data.
- Only one report lists a problem (0.60); the other three list none. No acceptance criterion, selection or decision depends on that run alone: the 0.45, 0.50 and 0.55 reports give the same figures. The decision (no variant meets the dev gate) stands.
- Correction after the adversarial review: the identical results across the four reports are explained mainly by the V3 constant never being applied (see the correction in `2026-12-10-results-and-recommendation.md`), so case-for-case equality is weaker evidence of non-contamination than stated above. The no-impact conclusion rests on the isolation of the fixtures (random run id, search scoped by subject and student) and on the failure being confined to the last cleanup step; Re-confirmed with protocol 2: one run at a time, no problems listed, and the `none`, V1, V2 and V3-at-0.50 cases are identical to the protocol 1 reports.

## Correction (harness only)

- `context_comparison.exclusive_database`: a PostgreSQL advisory lock held for the whole run, taken before the schema is prepared. A second run on the same database is refused with "another run of the comparison is using this database".
- `runner._cleanup`: the message keeps its prefix and adds the exception kinds, so the next failure explains itself.

## Evidence

- Tests first: `_failing_run_harness_isolation.txt` (4 failed). Now `tests/unit/test_evaluation_isolation.py` passes; mutation (the refusal removed) makes the refusal test fail.
- Real overlap, offset 6 s, with the fix: run A completes, run B is refused; a later sequential run completes and leaves 0 tables behind.
- Full unit suite, ruff, ruff format and `mypy --strict app tests/evaluation` clean (see the last lines of the session report).
- No change in `app/`, API, schema, grants, skills, hooks or standards.

## Residual risks

- The lock covers the comparison command only; the other harness mode (`python -m tests.evaluation`) still can overlap with it on one database. Out of scope here.
- A crash of the process holding the lock releases it with the connection.
- Latency figures remain indicative only.

## Recommendation

GO to continue the evaluation work (the integrity of the dev runs is not compromised). The decision to keep `CHAT_RETRIEVAL_CONTEXT=none` is unchanged; any further measurement needs its own authorisation.
