# Step N+1 Report - Unit Tests and Database Verification

- Date: 2026-12-11
- Change: llm-usage-dashboard
- Agent: Claude Code

## Environment

Windows Application Control refuses the local `python.exe` and mypy (not circumvented), so the backend ran in disposable containers of the local test image (it differs from `uv.lock` in `filelock` 4.2.4 against 4.3.0 only; the change adds no dependency), with the worktree mounted read only, PostgreSQL data in memory and no volume.

## Results

- `ruff check --no-cache`, `ruff format --check`: clean. `mypy --strict app tests`: no issues in 401 files.
- Unit: 2535 passed, 11 skipped, 2 xfailed (base: 2501 passed).
- Integration (`not role_bound and not realmodel`): 1459 passed (base: 1442); coverage 79% overall, `services/llm_usage_dashboard.py` and the endpoint 100%.
- Job `privileges`, every step of `privilege_gate.sh` on two disposable clusters: 1258 tests, 0 failed, 0 errors, 0 skipped.
- Frontend: 957 passed, 1 skipped; types, lint, format, API types and build clean.
- Final run after the last change: see "Final gates" below.

## TDD evidence

- Frontend: `_failing_run_frontend.txt` (11 failed before the implementation).
- Backend: `_failing_run_backend.txt`. **Deviation:** recorded after the implementation, because nothing could run then; the new tests were run against the code of `d525c4f` and fail. Compensated with the mutation checks (`_mutation_checks.txt`).

## Assertions changed on purpose (task 4.1)

- Privilege matrix and inventory: the application role now selects `llm_usage_events` without `id`.
- Role tests of that table: the application reads the figures; `id`, whole rows and system columns stay refused, and the refusal must be "permission denied" (`ORDER BY xmin` had been failing for lack of an ordering operator, which proved nothing).
- Route classification, role-bound scenarios, `API_ONLY` settings and the API contract: the new route and its five settings.

## Database state

- The application database of the test cluster had 0 tables after the integration run. Every cluster, network and container was disposable and was removed. No persistent database was started, read or changed.

## Final gates

All on one version (fingerprint `7f9067cc21ab222a`: every changed and new file except this change's reports and checklist), run one at a time on 2026-12-11, after the last change (the TD-098 wording in the specification and proposal); an identical set of results had been obtained just before it. A first attempt on the previous version was stopped by the host for lack of memory during the integration suite and counts for nothing.

| Gate | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check` | clean |
| `mypy --strict app tests` | no issues in 401 files |
| Unit | 2535 passed, 11 skipped, 2 xfailed |
| Integration (`not role_bound and not realmodel`) | 1460 passed; coverage 79%; 0 tables left in the application database |
| Job `privileges` (includes migrations, `db-verify`, `alembic check`) | 1259 executed, 0 failed, 0 errors, 0 skipped |
| Frontend: lint, format, types, API types, coverage tests, build | clean; 957 passed, 1 skipped; coverage 97% of lines |
| Playwright Test (mocked API) | 50 passed, 11 skipped (need a real backend) |
| `openspec validate --all --strict`, `git diff --check` | 41 passed; clean |

Not run again: `docker compose up` of the whole stack. The change adds no dependency, migration or service and does not touch `docker-compose.yml`, which passes the new variables through the existing `env_file` entries.

Reused from earlier the same day, still valid because no application code changed afterwards: real server and browser report, backend and frontend failing runs, mutation checks, access probe of TD-095.

## Gates after the budget state fix

Version `244e13512f8db086`, one at a time, all after the last change: `ruff` and `mypy --strict` clean; unit 2549 passed, 11 skipped, 2 xfailed; integration 1460 passed (coverage 79%, 0 tables left); job `privileges` 1259 executed, 0 failed, 0 skipped; frontend lint, format, types, API types, build clean, 957 passed, 1 skipped; Playwright Test 50 passed, 11 skipped; `openspec validate --all --strict` 41 passed. These replace the figures above for this version. TDD evidence: `_failing_run_backend.txt` (both new groups failed first); mutation checks: `_mutation_checks.txt`.
