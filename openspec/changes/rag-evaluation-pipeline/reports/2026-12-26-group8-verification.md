# Group 8 verification (integrity after the pilot run)

- Date: 2026-12-26
- Agent: Claude Code (claude-sonnet-5-6)
- No Gemini call was made. The owner's databases, containers and configuration were not changed.

## Failing first

`group8-red.txt`: refusal rule and retry (import errors), calibration pairing, reference by order, class ranking
and pipeline cap, the screen, and the tests of the review findings.

## Suites

- Unit (Windows host, after the last change): 3555 passed, 124 skipped, 3 failed and 4 errors, all known limits of this host
  (environment variable longer than 32767 characters, subprocesses with a stripped environment). Integration was
  run before the last judge and pipeline edits, which no integration test imports.
- Integration (disposable `pgvector/pgvector:0.8.7-pg15`, `not role_bound and not realmodel`, five batches
  because the machine ran out of memory in a single background run): 1873 passed, 40 skipped, 0 failed.
- Migrations: `upgrade head`, `check` (no new operations), `downgrade base`; only `alembic_version` remains. The
  change has no migration.
- `ruff check --no-cache`, `ruff format --check`: clean. `mypy --strict app tests` (container): 544 files, clean.
- Frontend: Vitest 1489 passed, 1 skipped; typecheck, lint, format:check, check:api-types, build: clean.
  `e2e/admin-quality.mocked.spec.ts`: 4 passed on port 5299.

## Offline rehearsal (stand-in, no network)

- Unusable judge output, per engine, 0 / 1 / 2 times: RAGAS 160 / 161 / 160 requests, DeepEval 32 / 33 / 33.
  Once: retried and scored. Twice: retried, stays missing. Docker resources unchanged.
- Whole chain: the first rehearsal showed that a DeepEval run whose resume sent nothing produced an invalid
  result file; after the fix all stages finished (237 requests) and the assessment read `not_comparable`.

## Real server

Disposable database with a restricted role and `asistenteia-backend:latest` with a copy of `backend/app`, one
added result with one partial refusal and one abstention.

| request | admin | anonymous | student | teacher |
|---|---|---|---|---|
| GET /runs | 200, `lost_answers` 2, `partial_refusals` 1 | 401 | 403 | 403 |
| GET /runs/{id} | 200, `partial_refusal` per case | 401 | 403 | 403 |
| GET /comparison | 200 | 401 | 403 | 403 |

Unknown identifier 404, control characters 422, `POST /runs` 405. No 500 or traceback.

## Browser (Chromium, administrator with second factor, port 5299)

The run reads «Regresión», its reason «ans-ia01 (negativa parcial), ans-ia02 (se abstuvo)», and the case table
marks «Negativa parcial» with its score (`kan8f2-negativa-parcial.png`). No console error. All disposable
containers, networks and processes were removed.

## Limits

- The rule was not exercised on new model answers: the corpus is the pilot and the archived answers.
- `trial` and `spike` record `unusable_retries: 1` in their settings and make no second attempt.
