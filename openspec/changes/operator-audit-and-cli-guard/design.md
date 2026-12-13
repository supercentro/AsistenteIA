# Design

## Context

See proposal.md. The CLI role holds column `UPDATE` on `users` (matrix in `app/db_privileges.py`); no trigger or function exists, and `db-verify` reports any in `public` as `foreign-objects`. The role names are configurable, and `db-grants` is the step that knows them. `log_statement` must stay `none` (statements may carry secrets), there is no row-level security, and functions created by the migrator are not executable by `PUBLIC`.

## Goals / Non-Goals

**Goals:** close account takeover with the CLI credential; make its writes visible; keep every command and HTTP contract.

**Non-Goals:** protection against the database administrator, the migrator or whoever controls the host; identifying the human operator; see proposal.md for the rest of the exclusions.

## Decisions

Owner decisions of 2026-12-12: 1, 2, 6 and 9 approved; 7 had to be a bounded, justified policy (no indefinite retention); the 365 days defined below were confirmed by the owner on 2026-12-12. Implementation is not authorised.

1. **Guard by `BEFORE UPDATE` trigger on `users` (approved).** `WHEN (current_user = <cli role>)`; raises on `OLD.role <> 'admin'`, on a lower `token_version`, and on a `mfa_generation` that is not `OLD`, `-abs(OLD)` or `abs(coalesce(OLD,0))+1`. Alternatives: row-level security (needs policies for every role and contradicts a verifier rule); one `SECURITY DEFINER` function per operation with no `UPDATE` grant (stronger, rewrites the repository and the matrix).
2. **Audit by `AFTER` triggers with a `SECURITY DEFINER` function (approved).** Row triggers on `users` insert and update, a statement trigger with a transition table on `llm_usage_events` delete; fixed `search_path`; `db_role` from `session_user`. Table `operator_audit_events` with no grant to any runtime role. Alternative: the application writes the record, which misses direct statements, the threat of TD-100.
3. **Who installs what.** Migration `0016` creates only the table. `db-grants` creates functions and triggers in the same transaction as the grants, because it knows the role names; `db-migrate` already runs it. A database migrated without it (development with one superuser) has the table and no guards, as it has no role separation.
4. **Verifier allowlist.** The guard objects are declared next to the matrix; `db-verify` compares name, table, timing, events, enabled state, function body, owner, security mode and search path, and keeps reporting everything else.
5. **Logging.** The CLI configures its own logger to standard error at `INFO`, independent of `LOG_LEVEL` of the API. Third-party loggers keep their level, so no SQL or parameter is printed. The test runs the real process and does not set a level.
6. **What is recorded (approved).** Column names, account id, role of a created account, purged count. No self-declared operator name (free text could carry personal data and proves nothing).
7. **Retention: 365 days (confirmed by the owner on 2026-12-12).** Why: operator actions are rare, so the volume is very small; misuse of an operator credential can be found months later and a year covers one full academic year and its review; the records hold account identifiers and column names only, but they are personal data (pseudonymous) and survive a deleted account, so they must expire. 90 days (the period of the usage records) was rejected as too short to investigate, indefinite retention as disproportionate. The period is a constant, not a setting, so a configuration file cannot shorten or extend it; changing it changes the spec. Purge: a new database command `db-audit-purge`, run as the migrator, deletes older records and records its own count; no runtime role gets a privilege for it. It is a documented operator step at least every 7 days (owner decision of 2026-12-13, replacing 90 days, which allowed about 455 days; no scheduler exists), so a record can be kept up to about 372 days if the step is followed, and longer if it is not. A daily run is advisable once the step is automated. This is an engineering proposal, not a legal opinion: real data needs that confirmation.
8. **Downgrade.** `0016` downgrade drops the guard functions (by their fixed names, with their triggers) and the table; the records are lost, so it is owner-authorised and rehearsed on a disposable copy first.
9. **Two Pull Requests (approved).** PR-1: logging and its test (no schema). PR-2: migration, guards, audit, purge, verifier, documentation. TD-100 stays **open** with severity provisionally **High**; PR-2 rewrites what is closed and what remains, and the severity is reviewed by the owner then.
10. **What is traced.** Only **committed** writes of the CLI role are audited persistently: the record is written by the same transaction, so it commits or rolls back with it. A refused or rolled-back write leaves **no** audit record. A refusal by a command is visible only in its log line (decision 5), which is best effort and not persistent; a refusal of a direct statement has no guaranteed trace (PostgreSQL's default error logging may write it to the server log, possibly with literal values typed in the statement; this change neither relies on it nor changes server settings). Persisting attempts would need a writer outside the transaction and is out of scope.

11. **Implementation notes of PR-2 (2026-12-12, from its adversarial review).** The triggers are `ENABLE ALWAYS`, so a replica session setting does not switch them off, and are written with `CREATE OR REPLACE`, which needs no exclusive lock. `db-verify` also reports any rule on a table of `public`. `db-adopt` accepts the three declared functions and moves their ownership. A record's time is `clock_timestamp()`. Not changed: decision 1 still allows any higher token version (see TD-100).

## Risks / Trade-offs

- A future command that must change a non-administrator is refused by the database -> the guard and its spec are changed deliberately, with tests.
- `db-grants` not run after the migration leaves no guard -> `db-verify` reports the missing objects; it is a step of the upgrade.
- The CLI can still create teacher and administrator accounts, and `.env.cli` may hold `MFA_MASTER_KEY` -> recorded, not prevented (residual; TD-101).
- Migrator, administrator or host access can remove guards and records -> residual; needs an external record.
- Log lines of `run --rm` containers disappear with the container -> committed writes have the database record; refused and rolled-back attempts have no persistent trace (residual).
- The purge step is not run -> records outlive the period; the upgrade and operation guide lists it, and the residual is stated in TD-100.

## Migration Plan

Rehearse `0016` on a disposable restore (upgrade, grants, `db-verify`, commands, downgrade, upgrade); then, only with separate authorisation: backup, stop services, `db-migrate`, `db-verify`, restart without bootstrap. Rollback: previous images and `0016` downgrade, or restore.
