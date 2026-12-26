# Step N+1 Report - Unit Tests and Database Verification

- Date: 2026-12-25
- Change: rag-regression-detection
- Agent: Claude Code (claude-sonnet-5-6)

## Commands Executed

- Targeted: `uv run pytest` over the quality, assessment, retrieval regression, contract and harness tests
- `uv run pytest tests/unit` (Windows host, and in a Linux container of the project image)
- `uv run pytest tests/integration -m "not role_bound and not realmodel" --cov=app`
- `ruff check --no-cache`, `ruff format --check`, `mypy --strict app tests` (in a container), `alembic check`
- Frontend: `typecheck`, `lint`, `format:check`, `check:api-types`, `vitest run --coverage` (on a copy with
  the API port replaced), `npm run build`, `playwright test` (own server on 15261)

## Unit Test Results

- Unit, Linux: 3411 passed, 11 skipped, 23 deselected, 1 xfailed
- Unit, Windows host: 3293 passed, 3 failed, 4 errors. All seven are limits of this host (an environment
  variable longer than 32767 characters; subprocesses with a stripped environment fail with WinError 10106)
  in practice, signal and worker tests that this change does not touch. They pass on Linux.
- Integration: 1871 passed, 40 skipped, 565 deselected; total coverage 81 %
- Frontend: 1486 passed, 1 skipped; coverage 96 % of statements. Browser: 172 passed, 16 skipped
- Not run: the `role_bound` and `realmodel` groups (as in CI), and `docker compose up` of the full stack
  (no Dockerfile, compose file or dependency changed, and the owner's stack is not to be touched)
- One `LoginPage` test failed once under load and passed alone and in the next full runs

## Database State Verification

Throwaway container `kan8-db`, never the owner's database.

| Database | Before | After |
|---|---|---|
| `asistenteia` (disposable stack) | 20 tables, 3 accounts, no subject, document or conversation | the same |
| `asistenteia_test` | empty | empty |

No restoration needed.

## Outcome

PASS
