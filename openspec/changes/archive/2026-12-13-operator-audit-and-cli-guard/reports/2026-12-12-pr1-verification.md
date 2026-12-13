# PR-1 verification (command logging, tasks 1.1 and 1.2)

- Date: 2026-12-12. Agent: Claude Code. All databases disposable; the local stack was not touched.

## Failing runs before the implementation

| Tests | Run | Result |
|---|---|---|
| `test_cli_operator_log.py` (unit and integration) | first version | 12 failed, 1 passed (`--help`) |
| `test_cli_operator_log_failures.py` | after the first review | 6 failed, 6 passed |
| `test_cli_operator_log_adopt.py` | after the second review | collection error: `DbRefusedError` did not exist |

## Final gates and suites

- `ruff check --no-cache`, `ruff format --check`: clean. `mypy --strict app tests`: no issues (414 files).
- Unit: 2635 passed, 11 skipped, 2 xfailed.
- Integration (not role-bound): 1561 passed. Role-bound: 476 passed.
- A first role-bound run on the final code gave 470 errors: the manual run below had left the four roles
  in that disposable cluster. On a recreated cluster it passed.
- `openspec validate --strict`: valid. `git diff --check`: clean.

## Real commands (manual verification)

On a disposable PostgreSQL: `db-bootstrap`, `db-migrate`, `db-grants`, `db-verify`, `create-admin`,
`admin-disable`, `admin-enable`, `admin-mfa-enroll`, `admin-mfa-reset`, `admin-revoke-sessions`,
`llm-usage-purge`, `db-adopt` (dry run and rollback) each printed one operator line with `result=ok`.
A missing administrator, a system database and `--remove-roles` without `--rollback` printed one line with
`result=refused`. `llm-usage-report` (read only) printed none. `db-migrate` also prints Alembic's usual lines.

curl and Playwright: not applicable, no HTTP or user-facing behaviour changes.

## Adversarial reviews (separate agents, read only)

1. FAIL: four Majors (format gate; `ok` then `failed`; `refused` after writes; no line on Ctrl-C). Fixed.
2. FAIL: one Major (`db-adopt --rollback` could log `refused` after ownership changed), and minors. Fixed.
   Re-check by the same reviewer: **PASS WITH GAPS**, no Blocker or Major.

## Residual

- r1: `db-grants` with the wrong identity logs `failed` although nothing changed; so does an invalid identifier.
- r2: no automated test runs a successful `db-*` command as a process, nor an output failure after a database commit.
- The line is not persistent; a killed process prints none; a direct statement with the CLI credential leaves none.
- TD-100 stays open (High): the row guard and the database audit are PR-2.
