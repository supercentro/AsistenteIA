# Step N+1 Report - tests and database state

- Date: 2026-12-26
- Change: rag-evaluation-pipeline
- Agent: Claude Code (claude-sonnet-5-6)

## Failing first

| group | failing run |
|---|---|
| assessment rules | 41 failed, 3 passed (the manifest refused `golden_sets`) |
| screen | 1 failed, 11 passed |
| answers checkpoint | 1 collection error (module missing) |
| DeepEval `--regression` | 3 failed, 12 passed |
| calibration | 1 collection error (module missing) |
| budget of a crashed stage | 1 failed, 27 passed |

Deviation: the first tests of `test_pipeline.py` and `test_pipeline_results.py` were written immediately before
their code and no failing run of them was recorded.

## Database

Disposable `pgvector/pgvector:0.8.7-pg15` on a random loopback port. Before: no table. After the suite: no
table. `alembic upgrade head`, `check` ("No new upgrade operations detected") and `downgrade base` pass; only
`alembic_version` remains. The change has no migration. The owner's databases were not used.

## Results

- Integration: 1879 passed, 0 failed, 42 skipped, 557 setup errors. All 557 are in the `role_bound` and
  `realmodel` groups (compared id by id with `--collect-only -m`), not run here, as in CI and phase 1.
- Unit, Windows host: 7 known limits of this host remain (2+2 environment variable longer than 32767
  characters, 3 subprocesses with a stripped environment).
- `ruff check --no-cache`, `ruff format --check`: clean. `mypy --strict app tests` (container): 541 files, clean.
- Frontend: Vitest 1487 passed, 1 skipped (on a copy with the API port replaced); typecheck, lint,
  format:check, check:api-types, build: clean.
- DeepEval `verify_offline.py` in its isolated image with `--network none`: all checks passed; only 127.0.0.1 contacted.
