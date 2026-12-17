# Step 5: unit tests and database verification (2026-12-16)

Disposable PostgreSQL 15 + pgvector containers and Python 3.12 containers only (the host blocks native mypy and uvicorn); the owner's stack and databases were not touched. Fictitious data.

## Red first (TDD)
`2026-12-16-red-backend.txt`: before the implementation the pure module and the route did not exist (collection error). Deviation: the frontend panel code was written before its tests; it is compensated, as `docs/base-standards.md` 9.2 requires, by frontend mutation checks (8 guarded behaviours removed in turn, a test fails each time: `2026-12-16-mutation-checks.txt`). The fix for review finding 1 was test first (both new tests failed before the code change, and fail again on the mutation).

## Baseline
Two different things were called baseline and the report separates them.
- **Database pre-test baseline (what `docs/openspec-tasks-mandatory-steps.md` requires):** the disposable cluster was freshly migrated to head 0018 and had 0 users before the run (measured); the practice tables were not counted before the run, which is a gap of this report (a fresh database implies 0). Before the first saved practice the route answered `attempts 0` (curl case 6 and 7).
- **Test baseline on unmodified `main`:** attempted from a partial archive (backend, docs, `.github`, `openspec` only): 7 failed and 29 errors in unit and 546 errors in integration, caused by files missing from the partial copy. It is **not a valid baseline and is not used**; `main` was green in CI at `696f6de`, and the pull request CI is the comparison.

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

## Database state (post-test validation)
The route reads only. In the curl run (`2026-12-16-curl-manual-testing.txt`) the tables hold exactly the one saved attempt (3 answers) that the test made through the existing endpoint; the route created no row. The measurement database (1 200 000 answers) was disposable and dropped with its container.

Post-test: 1 saved attempt and 3 answers (made through the existing endpoint). State restored: **No** for the disposable cluster, by design: it is discarded with its containers; nothing of the owner's databases was touched.
