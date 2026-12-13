# PR-2: unit tests and database verification (tasks 2.1 to 2.6, 3.1, 4.1)

- Date: 2026-12-12. Agent: Claude Code. Branch `feature/operator-audit-and-cli-guard-pr2` from `main` (`8392527`).
- Only disposable PostgreSQL 15 + pgvector containers (tmpfs). No persistent database, the local stack was not touched.

## Failing runs first

| When | Run | Result |
|---|---|---|
| Before the implementation | `test_db_roles_operator_audit.py`, `test_db_admin_verify_guards.py` | collection error: `app.db_admin.audit` did not exist |
| Before the review fixes | the two files and `test_db_admin_adopt.py` | 5 failed, 96 passed: adoption refused the guard functions; transaction time in records; rule and not-always-enabled trigger unreported; replica setting switched the guard off |

The first red run is a collection error, not one failure per scenario (deviation from the TDD evidence rule);
it is compensated with the mutation checks below.

## Mutation checks (task 2.6), on the final code

Each mutant was applied to `app/db_admin/guards.py`, the guard and verifier tests run, and the file restored.

| Removed | Result |
|---|---|
| role condition | 18 failed, 53 passed |
| token version condition | 2 failed, 69 passed |
| factor generation condition | 8 failed, 63 passed |
| guard trigger | 36 failed, 35 passed |
| account audit trigger | 10 failed, 61 passed |
| purge audit trigger | 2 failed, 69 passed |
| `ENABLE ALWAYS` | 19 failed, 52 passed |

## Final suites and gates

- Unit: 2637 passed, 11 skipped, 2 xfailed. Integration: 1561 passed. Role-bound: 548 passed.
- `ruff check --no-cache`, `ruff format --check`, `mypy --strict app tests` (419 files): clean.
- `openspec validate --strict`: valid. `git diff --check`: clean. `docs/api-spec.yml` unchanged.

## Changed existing tests (task 3.1)

| Test | Why |
|---|---|
| `test_db_roles_account_security` (CLI role writes) | it wrote teacher and student rows with the CLI role, which is now refused; it asserts that and writes an administrator |
| head revision in `test_db_admin_grants`, `test_db_roles_lifecycle`, `test_migrations_user_role_default` | `0016` |
| `test_cli_database_commands`, `test_least_privilege_coverage` | new command `db-audit-purge` |
| `test_db_admin_adopt` | adoption with the guards, before and after a rollback |
