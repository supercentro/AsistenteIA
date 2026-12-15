# Step 6: unit and integration tests and database verification

2026-12-15. Disposable containers (Python 3.12, PostgreSQL 15 with pgvector, Playwright image), fictitious data, fake model and embedder. No persistent database, no provider.

## Failing runs before the implementation

| Suite | Result |
|---|---|
| `test_practice_assessment_api.py` | 32 failed, 1 passed |
| `test_practice_progress.py` | collection error (module did not exist) |
| `PracticeHistory.test.tsx`, `practiceComparison.test.ts` | 12 failed, 1 passed |

**Deviations:** no failing run was recorded for the migration tests. Written after the code: the role-bound scenario, the race tests and the isolation tests (from the review), the two component tests of a pending and an unknown save, and the Playwright test. Compensation: mutation checks for the consent re-check under lock, the shared lock and each subject and document filter; each mutation makes a test fail.

## Final results

| Gate | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check`, `mypy --strict` | clean (447 files) |
| Backend unit | 2935 passed, 11 skipped, 2 xfailed |
| Backend integration (without `role_bound` and `realmodel`) | 1743 passed |
| Privilege gate, 7 stages on two new clusters | all pass: privilege unit 156, role suites 551, roles mode 707 |
| `alembic check` | no new upgrade operations |
| Migration `0018` upgrade and downgrade, `db-migrate`, `db-verify`, drift self-check | pass |
| Vitest | 1050 passed, 1 skipped; statement coverage 96.3 % |
| Playwright Test | 56 passed, 11 skipped (need a real backend) |
| `tsc`, ESLint, Prettier, build, generated types against `api-spec.yml` | clean |
| `openspec validate --strict` | valid |

The last run of every gate covered the final code (including the `document_id` filter and the warning at the limit); after it, only a formatting change of one file was made, and ruff, format, mypy and 91 tests (contract, practice API, races, role coverage) were repeated.

## Failures seen and fixed on the way

- 201 integration tests accepted the old policy version by hand.
- Role test and student practice test did not know `{attempt_id}` and `revision`.
- The privilege gate failed once: the 7 new operations were not registered as role-bound scenarios.
- One Vitest upload test exceeded 5 s once under coverage while the gate ran in parallel; it passed in the three later runs.

## Not done

Backend coverage was not measured. No dependency audit (no dependency changed).

## State after

Only disposable databases were written; the containers are removed.
