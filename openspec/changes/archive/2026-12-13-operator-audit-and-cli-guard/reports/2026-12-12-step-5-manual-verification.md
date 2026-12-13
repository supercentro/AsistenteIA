# PR-2: manual verification and recovery rehearsal (tasks 5.1, 5.2)

- Date: 2026-12-12, on the final code. Disposable containers, fictitious data, removed afterwards.

## Upgrade on a restored copy

A database at `0015` with a teacher, a student and one old usage row was dumped, restored into a second
database (source dropped), upgraded with `db-migrate`: the `users` rows have the same digest before and after,
`db-verify` had no findings and `alembic check` no drift. `db-migrate --downgrade 0015` left no audit table,
trigger or function; a new upgrade gave no findings.

## Commands and direct statements

`create-admin`, `create-teacher`, `admin-reset-password`, `admin-disable`, `admin-enable`, `admin-mfa-enroll`,
`admin-mfa-reset`, `admin-revoke-sessions`, `llm-usage-purge`, `db-audit-purge`, `db-grants`, `db-verify`:
exit 0, `result=ok`; `llm-usage-report` (read only): exit 0, no line.

With `psql` as the CLI role, each of these was refused with `42501`: changing the password of non-administrators,
lowering a token version, clearing a factor generation, changing a role, reading the audit, deleting from it,
disabling triggers, `session_replication_role = replica`.

Records read as the migrator: insert 2, update 6, purge_usage 1, purge_audit 1; none contains an email,
a hash or a name.

## HTTP (curl against a disposable API)

Administrator: login 200, second factor 200, `/users/me` 200, logout 204, `/users/me` 401.
Student: register 201, login 200, `/users/me` 200, logout 204.

Playwright: not applicable, no user-facing or HTTP change.
