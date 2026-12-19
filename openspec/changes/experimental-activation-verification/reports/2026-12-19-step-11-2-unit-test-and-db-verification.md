# Step N+1: unit tests and database state (task 11.2)

- No application code changed in this change, so no existing test changed.
- `uv run ruff check --no-cache .` in `backend`: All checks passed. `uv run ruff format --check .`: 509 files already formatted.
- Backend unit suite (`uv run pytest tests/unit`) run locally on Windows: the failures are local-environment ones that pass on Linux CI: `test_chunker*.py` (module `langchain_text_splitters` not installed in the local environment), `test_worker_health.py`, `test_worker_settings.py`, and two collection errors in `test_signal_rules.py` / `test_practice_rules.py` (very long parametrised ids on Windows). Everything else passed; one expected xfail (TD-069). CI on the pull request is the authority.
- Frontend: `npm run typecheck`, `npm run lint` and `npm run format:check` pass with the five new specs and the helper `e2e/support/syntheticWorld.ts`.
- Database of the disposable stack: revision `0019` at start; the figures of each suite are in `evidence/results/*.jsonl`; the stack was destroyed afterwards. `alembic check` is not run locally (launcher blocked by App Control, not circumvented); it runs on CI.
- Owner's database: untouched; `state.sh` before and after are identical (`evidence/state-before-stageA.txt`, `state-after-stageA.txt`).
