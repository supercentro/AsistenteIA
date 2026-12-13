# Proposal: scheduled-audit-purge

## Why

`db-audit-purge` runs only when the owner remembers it (every 7 days, decided 2026-12-13), and recording each run has
needed a documentation Pull Request. A missed run makes audit records older than the 365-day retention.

## What Changes

- A runner for the operator's Windows machine that purges when 7 days have passed since its last success, as a
  one-off `migrate` container started with `--no-deps`, and records the outcome in a local log.
- A script that registers that runner in Windows Task Scheduler; by default it only shows what it would do.
- A failed attempt is visible (exit code, log, desktop notification) and is retried the next day.
- The development guide stops asking for a record in the repository after each run.

Unchanged: the 365-day retention, the `db-audit-purge` command, database privileges, schema and API.

Out of scope: registering the task on the owner's machine (needs the owner's authorisation), schedulers for Linux or a
deployed environment (none exists), starting Docker Desktop or any service.

## Capabilities

### New Capabilities

### Modified Capabilities
- `operator-accountability`: adds the unattended execution of the purge.

## Impact

`backend/ops/` (new), `backend/tests/unit/` (new tests), `backend/.dockerignore`, `docs/development_guide.md`,
`docs/technical-debt.md` (TD-100). The migrator credential stays in `backend/.env.migrate`; no new copy of it.
