# Step 5: unit tests and database verification (2026-12-16)

Disposable PostgreSQL 15 + pgvector containers and Python 3.12 containers only (the host blocks native mypy and uvicorn); the owner's stack and databases were not touched. Fictitious data.

## Red first (TDD)
`2026-12-16-red-backend.txt`: before the implementation the pure module and the route did not exist (collection error). Deviation: the frontend panel code was written before its tests; it is compensated by the mutation checks of the backend rules and by the 11 panel tests plus the committed Playwright spec, which fail if the panel is removed. The fix for review finding 1 was test first (both new tests failed before the code change, and fail again on the mutation).

## Baseline
A baseline of unmodified `main` was attempted from a partial archive of the repository (backend, docs, `.github`, `openspec` only): 7 failed and 29 errors in unit, 546 errors in integration. Those are environment artifacts of the partial copy (files outside the archive), not a valid baseline; it is not used. `main` itself was green in CI (merge `696f6de` of PR #125).

## After the last code change
| Gate | Result |
|---|---|
| `ruff check --no-cache` | clean |
| `ruff format --check` | clean (one test reformatted after the last full run, then re-checked) |
| `mypy --strict app tests` | no issues in 460 files |
| unit | 2969 passed, 11 skipped, 23 deselected, 2 xfailed |
| integration | 1820 passed, 553 deselected (the changed test file re-run after its format-only edit: 30 passed) |
| privilege gate (7 stages) | all exit 0; privilege-unit 156 passed, role-suites 553 passed, roles-mode 716 passed |
| frontend | prettier, eslint, tsc clean; vitest 68 files, 1088 passed, 1 skipped; build ok; Playwright mocked 58 passed, 11 skipped (real-backend specs) |
| `alembic check` | no model or migration file changed in this change (head stays 0018) |

## Database state
The route reads only. In the curl run (`2026-12-16-curl-manual-testing.txt`) the tables hold exactly the one saved attempt (3 answers) that the test made through the existing endpoint; the route created no row. The measurement database (1 200 000 answers) was disposable and dropped with its container.
