# Proposal

## Why

The analysis of TD-100 (2026-12-12, read-only) found two gaps. The command-line database role can change `password_hash`, `disabled_at`, `token_version` and the factor columns of **every** account, because "administrators only" is a condition in application code: whoever holds `CLI_DATABASE_URL` can take over a student or teacher account and read, through the API, data the role itself cannot read. And the operator commands leave no trace at all: `app.cli` never configures logging, so its `operator command=...` lines are discarded at run time (the tests force the level and hide it), and no table records anything.

## What Changes

- The command-line tool emits one log line for every command that writes, and for every refusal, carrying at most the command, the account identifier or a count, and the result.
- The database refuses the CLI role any `UPDATE` of an account that is not an administrator, and any step backwards of the token version or of the factor generation.
- Writes of the CLI role (accounts created and changed, usage records purged) are recorded by the database in an append-only audit table that the CLI role cannot read or write. Column names and identifiers only, never values.
- Audit records are kept 365 days; a new database command, run as the migrator, purges older ones.
- Only committed writes are audited; refused or rolled-back attempts have no guaranteed persistent trace.
- `db-grants` installs these guards with the privilege matrix, and `db-verify` accepts exactly them and reports any other, changed, disabled or missing one.
- Migration `0016` creates the audit table. Applying it to any persistent database is a separate, explicitly authorised step.
- TD-100 stays open, severity provisionally High, and is rewritten with what is closed and what remains.

Out of scope: removing the CLI role's `SELECT` of `password_hash`; limiting how old a purged usage record must be; an identity of the human operator; a command or screen to read the audit; a scheduler for the purge; persistent records of refused attempts; external or tamper-proof log shipping; row-level security; TD-101; any HTTP, frontend or Gemini change. The change stays inside the approved MVP (it hardens existing administration, adds no feature for any user role).

## Capabilities

### New Capabilities
- `operator-accountability`: what the operator commands log and what the database records about their writes.

### Modified Capabilities
- `database-roles`: the CLI role is limited by row, not only by column, and the verifier accepts the declared guard objects and only those.

## Impact

- **Authorization and isolation:** narrows the CLI role; the application and worker roles are unaffected. No HTTP authorization changes.
- **Personal data:** the audit holds account identifiers (pseudonymous), no names, emails or values. Rows outlive a deleted account.
- **External services (Gemini):** none.
- **Contracts:** `docs/api-spec.yml` unchanged. `docs/data-model.md` changes (table, identities and privileges). Command output on stdout is unchanged; log lines appear on stderr.
- **Code:** `app/cli.py`, `app/db_admin` (grants, verify), `app/db_privileges.py`, one model, migration `0016`, tests. Docs: `development_guide.md`, `technical-debt.md`, `backend-standards.md` only if a rule changes (needs separate approval).
