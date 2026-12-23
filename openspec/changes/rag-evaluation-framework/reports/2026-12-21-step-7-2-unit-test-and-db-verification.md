# Step 7.2 Report - Unit Tests and Database Verification

- Date: 2026-12-21
- Change: rag-evaluation-framework
- Agent: Claude Code

## Commands Executed
In the throw-away test image with the branch mounted read-only, database `ragfw-db`:
- `python -m pytest -q tests/unit`
- `python -m pytest -q tests/integration -m "not role_bound and not realmodel"`
- On the host, for the tests that need git: `pytest tests/unit/test_deployment_files.py tests/unit/test_environment_files.py`
- `ruff check --no-cache .`, `ruff format --no-cache --check .`, `mypy --strict app tests`

## Unit Test Results
- Targeted tests: 351 passed (evaluation and source review, before the adapter work), then the judge tests 62 passed
- Unit suite: 3074 passed, 0 failed, 11 skipped (git not in the container), 1 xfailed (TD-069), 147 s
- The files with git-dependent skips, on the host: 81 passed
- Integration suite: 1868 passed, 564 deselected, 1094 s
- ruff: clean; format: clean; mypy: no issues in 496 files
- Notes: the first integration run was stopped by the harness for low memory of the machine, not by a
  failure; it was run again in a detached container.

Not run: the role-bound suite and privilege gate (CI job `privileges`); this change touches no schema,
grant or repository.

## Database State Verification
- Pre-test baseline: 0 public tables in `asistenteia_test`; databases `asistenteia`, `asistenteia_test`, `postgres`
- Post-test validation: the same
- State restored: Yes (no action needed)

## Outcome
- Step 7.2 status: PASS
- Blocking issues: none
