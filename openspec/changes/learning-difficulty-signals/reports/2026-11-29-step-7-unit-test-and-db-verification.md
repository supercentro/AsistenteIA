# Step 7 Report - Unit Tests and Database Verification

- Date: 2026-11-29
- Change: learning-difficulty-signals
- Agent: Claude Code

## Environment

Disposable PostgreSQL 15 + pgvector 0.8.7 on `tmpfs`, internal network; Linux image of Feature 3
(same lock file, checked by hash); worktree read-only. No command targeted a persistent database; no
model was called. Code under test recorded by hash before the run and unchanged after it.

## Commands and results (final code)

| Command | Result |
|---|---|
| `mypy --strict app tests` | no issues, 332 files |
| `pytest tests/unit` | 2165 passed, 11 skipped (git not available), 23 deselected, 2 xfailed |
| `pytest tests/integration -m "not role_bound and not realmodel"` | 1191 passed, 455 deselected |
| `privilege_gate.sh` (all steps) | 1143 tests, no drift, `alembic check` clean |
| `ruff check --no-cache`, `ruff format --check` | clean |
| `vitest run --coverage` (copy, API redirected to an unused port) | 735 passed, 1 skipped, 49 files, 97.1 % statements |
| `npm run lint`, `format:check`, `typecheck`, `check:api-types`, `build` | exit 0 |
| `npm run test:e2e` (own server, port 5229) | 37 passed, 9 skipped (real-backend specs) |
| curl script of step 8, run again | all assertions passed |
| `npm audit` | 0 vulnerabilities |
| `pip-audit` | not run; no backend dependency changed |

The privilege gate failed once during the work (the new route was missing from `SCENARIOS`) and
passed after the fix.

## Database state

- Before: empty disposable databases. After: the fixtures drop everything; containers removed.
- The step-8 database kept identical row counts before and after the reads.
- The owner's containers, volumes and databases were not touched.

## Outcome

Gates PASS. This is not a GO for a Pull Request: two Major findings of the review and tasks 3.4, 5.1
and 11 are open.

## Round 2 (after the corrections, final code)

The table above is of the first version. Same environment; 34 code files recorded by hash before and
unchanged after.

| Command | Result |
|---|---|
| `mypy --strict app tests` | no issues, 332 files |
| `pytest tests/unit` | 2207 passed, 11 skipped, 23 deselected, 2 xfailed |
| `pytest tests/integration -m "not role_bound and not realmodel"` | 1198 passed, 455 deselected |
| privilege gate (all steps) | role suites 455 passed, role mode 540 passed, privilege unit 148 passed, no drift, `alembic check` clean |
| `ruff check --no-cache`, `ruff format --check` | clean |
| `vitest run --coverage` (copy, API redirected to an unused port) | 735 passed, 1 skipped, 97.1 % statements |
| `npm run lint`, `format:check`, `typecheck`, `check:api-types`, `build` | exit 0 |
| `npm run test:e2e` (own server, port 5229) | 37 passed, 9 skipped |
| curl script of step 8 | all assertions passed |

A first static run of this round failed (one `mypy` error and five `ruff` findings) and was fixed
before these runs. The fix touched `signal_rules.py` after the rules were frozen for the validation:
readings of 200,000 random texts and the measurement on the new set are identical before and after.
A first e2e run failed (34 tests) because the server was started without the settings the mocked
specs need; repeated correctly, no code changed. `pip-audit` not run and `npm audit` not repeated:
no dependency changed.

## Final run (after the fixes of the incremental review)

On the code that stays (34 files by hash, unchanged afterwards): `mypy --strict` clean (332 files);
unit 2209 passed, 11 skipped, 23 deselected, 2 xfailed (repeated after the last document edits);
integration 1198 passed; privilege gate green (role suites 455, role mode 540, privilege unit 148, no
drift); `ruff` clean; vitest 735 passed, 1 skipped, 97.1 %; lint, format, typecheck, API types and
build exit 0; e2e 37 passed, 9 skipped; curl assertions passed; browser walkthrough at 1280 and 320
pixels with the final copy (one request, one link, no console error). Mutations 42 of 42 detected.
`openspec validate --strict` valid. The disposable containers and servers were removed.

## Closing run (after the owner's decisions and the last review)

Later edits touched comments, one API description with its generated types, documents and records; no
behaviour. All repeated on that tree (39 files by hash, unchanged afterwards): `mypy --strict` clean;
unit 2209 passed, 11 skipped, 2 xfailed; integration 1198 passed; privilege gate green (role suites
455, role mode 540, privilege unit 148, no drift); `ruff` clean; vitest 735 passed, 1 skipped,
97.1 %; lint, format, typecheck, API types and build exit 0; e2e 37 passed, 9 skipped. curl,
walkthrough, mutations and cost were not repeated: no behaviour changed.

The 11 skipped unit tests need git, which the test image lacks. In a disposable clone with the whole
change staged (no commit), the two files that hold them passed on the host: 80 passed, none skipped.
