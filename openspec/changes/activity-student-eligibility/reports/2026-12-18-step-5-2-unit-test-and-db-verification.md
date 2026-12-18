# Task 5.2 — unit, integration and role-bound verification

Date: 2026-12-18, run after the last code change except the two fixes listed under "CI findings" (re-run where stated). Fictitious data; Gemini never called.

## Environment

PostgreSQL 15 + pgvector 0.8.7 in disposable containers on loopback (one database for the integration suite, one cluster for the role-bound suite). The Windows host blocks the launchers of `mypy` and `alembic` (Application Control, os error 4551); they were not worked around and run in CI.

## Results

| Check | Result |
|---|---|
| `ruff check --no-cache` and `ruff format --check` (backend) | clean, 508 files |
| Unit suite | 2872 passed, 3 failed, 4 errors: all local-environment failures that also fail on the untouched tree (`test_worker_health` default, two `test_worker_settings` tests, huge parametrize ids in `test_practice_rules` and `test_signal_rules`); expected green on Linux CI |
| Integration suite (not role-bound), with coverage | 1818 passed, 40 skipped, total coverage 82% |
| Role-bound suite on a disposable cluster | 556 passed, 5 failed. 4 are the Windows API-process tests (`_overlapped`, WinError 10106) that cannot run here. 1 was real: `test_a_database_with_the_guards_can_be_adopted_again_and_after_a_rollback` counted 3 guard functions and the change adds a fourth; fixed to 4 and re-run (`test_db_admin_adopt.py`: 30 passed) |
| `db-bootstrap`, `db-migrate` to `0019`, `db-verify` on a fresh cluster (manual run) | "no findings: the database matches the design" |
| `openspec validate --all --strict` | 50 passed, 0 failed |

TDD evidence: `2026-12-18-step-2-7-failing-run.md`. Mutation checks: `2026-12-18-step-4-3-mutation-checks.md` (7 of 7 detected).

## CI findings of the first push (8b07bd7), fixed afterwards

- `mypy --strict` reported 7 errors, all in the new tests (an untyped SQLAlchemy call, `**dict` arguments, `app.openapi` and `app.routes` on a `TestClient`); fixed in the tests only.
- The adopt test above.

`alembic check` runs in the `privileges` job (`alembic_check.py`) and could not be run on this host.
