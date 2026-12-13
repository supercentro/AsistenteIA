# Upgrade of the local stack to `0016`

- Date: 2026-12-13. Authorised by the owner stage by stage: backup and rehearsal, preparation, window.
- Scope: the one local Compose stack, fictitious data. No shared or production environment exists.
- Code: `main` at `5ea14d5`. CI and CodeQL had passed on that commit.

## Before the window

- Backup `asistenteia_pre_0016_20261213T034518Z` (dump, roles, fingerprint of the 13 data tables, checksums), in two
  folders outside the repository.
- Rehearsal on disposable containers restored from it, stopping at the first failure: 71 checks, none failed. It
  covered upgrade, `db-verify`, `alembic check`, downgrade and re-upgrade, the guard over all 34 accounts, the audit of
  every operator command, the purge limits, the current API and worker on `0016`, and a second restore.
- Found in the rehearsal: with a write to `users` left open, the grants fail after the migration has committed, and the
  database stays at `0016` **without guards**. `db-verify` reports it and `db-grants` repairs it.

## Window

Script kept outside the repository (`window-0016.sh`, SHA-256 starts `404e40ba1a861394`); its log is kept with
the backup (SHA-256 starts `1480b33169038342`). Its failure paths were exercised with fake commands before the run.

| Step | Result |
|---|---|
| Preflight (read only) | revision `0015`, stack healthy, rollback tags `:pre-0016`, optional features off |
| `backend` and `worker` stopped | no other session on the database |
| Final backup `asistenteia_window_0016_20261213T040738Z` | two copies, checksums equal, restored and compared before migrating (dump SHA-256 starts `efe8fd0751bd4910`) |
| `docker compose run --rm --no-deps migrate` | `0015` to `0016`, grants applied; `bootstrap` not run |
| `db-verify` (migrator URL and the four role passwords only) | no findings |
| `alembic check` | no drift |
| Data | fingerprint of the 13 tables identical before, after and with the services running |
| Guards | three triggers, always enabled; an update of a non-administrator account under the CLI role refused (`42501`) |
| Audit | an insert under the CLI role produced one record inside a transaction that was rolled back; table empty afterwards |
| Services | code worktree at `5ea14d5`; `backend` and `worker` restarted; health and OpenAPI `200`, frontend `200`, request without token `401`, sign-in of an unknown account `401`; no traceback or permission error in the logs |
| Images | `migrate` and `cli` retagged to the rehearsed image; the others unchanged |

## Checked by the owner after the window

On 2026-12-13 the owner reported, from their own test on the upgraded stack: sign-in with an existing account PASS,
access to a subject PASS. This is the owner's report; no log or capture of it was taken.

## Publication

PR #91 (documentation) was merged as `1589b87`; CI (`backend`, `frontend`, `privileges`) and CodeQL passed on that
commit at the first attempt. On the pull request, one of the two `frontend` runs failed once and passed when the
failed job was run again (see TD-068).

## Not verified on the real stack

- Chat (it uses the real provider) and document upload: not exercised. They were exercised in the rehearsal with fake
  providers.
- A committed operator write and a purge: none was made.

## Pending

- `db-audit-purge` every 7 days, by hand; first run by 2026-12-20. Nothing is old enough to be deleted before December
  2027. No automation exists or is authorised. Operating proposal: `2026-12-13-weekly-purge-proposal.md`.
- The `migrate` and `bootstrap` containers created by an earlier upgrade still exist in state `Created`:
  `docker compose start` would run them. Removing them needs authorisation.
- TD-100 stays **open** and **High**.
