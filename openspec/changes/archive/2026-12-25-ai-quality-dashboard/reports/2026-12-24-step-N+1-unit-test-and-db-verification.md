# Unit tests, gates and database state (tasks 5.1 and 9.1, 2026-12-24)

All on the final code, in containers with the worktree mounted and throwaway PostgreSQL clusters created for this change.

| Gate | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check` | clean (570 files) |
| `mypy --strict app tests` | no issues (525 files) |
| `pytest tests/unit` | 3328 passed, 11 skipped (git not in the image), 1 expected failure (TD-069) |
| `pytest tests/integration -m "not role_bound and not realmodel"` | 1908 passed |
| `privilege_gate.sh role-suites` | 565 passed |
| `privilege_gate.sh roles-mode` | 725 passed |
| `alembic_check.py` | no drift (no migration in this change) |
| `openspec validate --strict` | valid |
| Frontend `vitest run --coverage` | 1459 passed, 1 skipped; 97 % of lines |
| Frontend lint, typecheck, format, `check:api-types`, build | clean |
| `npm run test:e2e` | 171 passed, 16 skipped (real-backend specs) |

The `realmodel` tests were not run: they need the embedding model and this change does not touch ingestion or retrieval. The browser-flow job of CI was not run locally.

## Database state

The suites ran on `asistenteia_test` and on the disposable roles cluster, both created for this change and removed at the end. The application database of the manual stack was read before removal: 3 synthetic users, 0 subjects, 0 rows in `llm_usage_events`. No other database was reached.

## Runs that do not count

- The first role-suite runs had 6 failures: the cluster accepted any password on `localhost` (`trust`). With `--auth-host=scram-sha-256` all 565 passed.
- One integration run overlapped an earlier one on the same database and failed widely; run alone it passed (lessons L93).
