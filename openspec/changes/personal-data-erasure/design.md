# Design

## Context

See `proposal.md`. Observed on `main` at `4f56604`:

- `users` is referenced by `enrollments.student_id` (CASCADE), `conversations.student_id` (CASCADE) and `subjects.teacher_id` (RESTRICT). Messages and sources cascade from conversations. Documents and topics hold no user reference.
- The API role may update the two consent columns and delete conversations; no role may delete users (`backend/app/db_privileges.py`).
- A token whose user no longer exists is already answered 401.
- The chat checks consent before retrieval and again in the transaction that stores the turn, which starts with an advisory lock per student and subject; the user row is not locked.
- The interface holds a student without current consent at `/consent`, from where only the policy and sign-out are reachable. The interface cannot delete a subject.
- `users` stores the latest acceptance only.

## Goals / Non-Goals

**Goals:** the three separate actions of the proposal, with the existing layering, error contract and least privilege.

**Non-Goals:** see "Out of Scope" in the proposal. No soft delete, queue, scheduled job or new role.

## Decisions

All decisions were approved by the owner on 2026-11-30 (`reports/2026-11-30-step-0-decisions.md`), **for development with fictitious data only**: E1, E5 to E8, E10 and E11 first; then E2 as B2, E3, E4 and E9 as recommended. Evidence for E3, E4 and E9: `reports/2026-11-30-e3-e4-e9-review.md`.

### E1. Contract changes
`DELETE /users/me` gains the password body of E4 and answers 204, 401, 403, 409, 422, 429, 500 and 503. New: `DELETE /users/me/consent` returning 200 `User`; `User.consent_withdrawn_at` (nullable). Alternative: `POST /users/me/consent/withdrawal`; rejected, the resource already exists. Pull Request 1 changes only the withdrawal parts of the contract.

### E2. How a withdrawal is stored (B2)
| Option | For | Against |
|---|---|---|
| A. Empty the two existing columns | no migration | destroys the evidence that consent existed while the data was processed |
| B. Add `users.consent_withdrawn_at` | one column | **rolling back is fail-open** (review M3): code that predates it ignores it and counts withdrawn users as consenting |
| **B2. Move the accepted version aside** (approved; replaces B) | earlier code fails closed; evidence kept | two columns; the profile shows an empty accepted version with a non-empty acceptance time |
| C. Table of consent events | full history | more storage, grants and erasure rules than needed now |

Migration `0010` adds `consent_withdrawn_at` (timestamptz) and `consent_withdrawn_version` (varchar 20), both nullable. A withdrawal, only when `consent_version` is not null, copies it to `consent_withdrawn_version`, empties `consent_version` and sets `consent_withdrawn_at`; `consent_accepted_at` is untouched. Accepting again sets version and time and empties both withdrawal columns, so only the latest cycle is kept. Valid consent stays the single comparison of `consent_version` with the configured version, which is why earlier code refuses a withdrawn user. `consent_withdrawn_version` is stored evidence only and is not returned by the API.

**Rolling back.** Reverting only the code leaves the columns in place and withdrawn users not consenting. Acceptances made by earlier code do not empty the withdrawal columns; that stale evidence is harmless to the check and is cleared by the next acceptance on the current code. The schema downgrade drops both columns and nothing else: withdrawn users stay without an accepted version, and the evidence of the withdrawal is lost unless the operator exported it first.

### E3. Who can delete a user (approved; privilege)
| Option | Against a code defect | Against SQL injection elsewhere in the API | Cost |
|---|---|---|---|
| **A. `DELETE` on `users` for the API role, with the guards below** (approved for fictitious data) | by code and tests, not by the database | no | one grant |
| B. A separate erasure role and connection | yes, for every other query | yes: the main connection cannot delete users (not against code execution in the process, which holds both secrets) | new role, secret, pool and compose changes: infrastructure and secrets, not authorised |
| B'. `SET ROLE` on the same connection | partly | no: injected SQL can also `SET ROLE` | role membership, which `database-roles` and `db-verify` forbid |
| C. Row level security on `users` | an unfiltered delete removes nothing | no: the API role can declare any id | policies for every role on `users`; reopens D4 of `database-least-privilege`; migration |
| D. Guard trigger with a declared id | an undeclared delete is refused | no: the API role can declare any id | `db-verify` rejects any trigger or function in `public`; the verifier design would change |
| D2. Statement trigger refusing more than one row | stops a mass delete | stops a mass delete in one statement, not one account at a time | same verifier change |
| E. Database function with definer rights | partly | no: it cannot verify the caller, and a single `SELECT` over `users` could call it for every row | same verifier and D4 objections |
| F. Command line only | no API privilege | yes | the contract operation stays unimplemented |

Measured: with A the role deletes **any** account that owns no subject, including every student in one statement; a teacher with a subject makes the whole statement fail. A is the smallest grant that implements the operation without new infrastructure, **not** the smallest capability. It also gives the API role, both accepted by the owner for fictitious data:

- **`LOCK TABLE users`** (verified: refused without the grant, possible with it), which would stop every authentication; extends R4 of TD-052 and its test.
- **Replacing an account:** delete it and insert one with the same email and another password hash (it would be a student, without the earlier data), which column privileges prevent through `UPDATE` today.

**Minimum scope with A:** only `DELETE` on `users`, nothing on the child tables, nothing for the worker or the CLI. **Guards:** one repository method taking only the authenticated user's id; delete by primary key; zero rows is answered 401 (the account is already gone); a dedicated syntax-tree test that forbids, in `app/`, any `.delete(...)` call whose receiver is a session by name (`session`, `db`, `self._session`, `self._db`; there is none today) and any `query(User)...delete()`, allows exactly one `delete(User)` construct (also written as `models.User` or `User.__table__`) and rejects `DELETE FROM users` and `TRUNCATE` literals, checked by mutation. It is a tripwire that does not cover built SQL. The privilege inventory cannot do this: it does not see `session.delete(obj)` (verified: adding one leaves its tests green); negative tests with a second account; `db-verify` pins the grant. **Limits of the guards:** a primary-key delete cannot affect two rows, so the row check only detects zero; nothing checks that the id is the right one, and nothing stops injection or another call site. Nothing in a request reaches the id: it comes from the signed token and the API has no route taking a user id (verified by reading in the review). **Atomicity:** one statement; PostgreSQL removes the dependants with it or nothing; the handler commits before answering.

**Condition:** B must be decided again, and recorded in `docs/technical-debt.md`, before any real data.

### E4. Re-authentication before deleting (approved; contract)
A stolen token is valid for up to 60 minutes (configurable to 1440) and cannot be revoked. The interface keeps it only in memory.

| Option | Stolen token alone | Unattended open session | Contract |
|---|---|---|---|
| Follow the earlier contract, confirm in the interface | deletes | deletes | none |
| **Require the current password** (approved) | cannot delete | cannot delete | request body, `403`, `422`, `429` |
| Require a token issued in the last few minutes | deletes while the token is fresh | deletes while fresh | one new error response |
| Deletion token from a new step-up call | cannot delete | cannot delete | two operations |
| Deferred deletion with a grace period | reversible | reversible | soft delete, job and status: out of scope |

`DELETE /users/me` takes a JSON body with `password` (1 to 128 characters, as sign-in). A wrong password is `403` with code `PASSWORD_CONFIRMATION_FAILED`, **not** `401`, because the interface ends the session on a `401`. Attempts are limited per authenticated account, applied after authentication: the existing limiter is per peer address, in memory, so reusing it as is would add a second bucket of guesses and let users behind one proxy share a limit. The limit is the new setting `ACCOUNT_DELETE_RATE_LIMIT`, default `5/minute` (proposed value; documented in `backend/.env.example` and validated like the others), keyed by `str(user.id)` with the existing `RateLimiter`, answered with `Retry-After`; every request with a well-formed body counts. Like the other limits it is per process and in memory, so it resets on restart; whoever holds a stolen token can use it up and delay the owner's own deletion by a window, and can also guess at that rate. No row lock is held while the password is verified. OpenAPI 3.0 gives no defined meaning to a body on `DELETE`: the generated types and a real server are checked in Pull Request 2, and if the body cannot be carried the decision returns to the owner. It protects only the account, its enrolments and the consent evidence: a stolen token can still read and delete all conversations and withdraw the consent. Nor does it protect against an attacker who knows the password or runs script in the page while it is typed. The withdrawal needs none: it is reversible. In the interface the password is not kept in query or mutation state after sending, a retry asks for it again, the confirmation panel gains an input, and a new session-end reason carries the "account deleted" notice.

### E5. Teachers with subjects
**Recommended: 409 as the contract says.** No reassignment exists. Deleting a subject destroys its students' conversations, and the interface offers no such control, so a teacher with subjects cannot finish by self-service; the page says whom to ask. Alternatives: add subject deletion to the interface (changes `frontend-app-shell`), or reassignment (new feature).

### E6. Effect on teacher statistics
**Recommended: change no rule.** Figures are computed on read, so the next read no longer counts the person. The deletion does not set `subjects.last_unenrolment_at`, as approved in D-P9f of `activity-privacy-hardening`; this change makes that residual reachable: a teacher who sees a student leave the roster can compare figures read before and after. Setting the marker would reopen D-P9f. Withdrawal does not filter statistics either: earlier activity stays counted (TD-072), a condition of enabling them. All the switches stay off.

### E7. Access of a student without consent
**Recommended: the account page is reachable while held**, linked from the consent screen. Without it, withdrawing would lock the student out of deleting their data in the interface. It widens the pending change `privacy-consent-ui`, to be reconciled when that change is archived: "Not accepting leaves only sign-out and the policy" (also asserted by its requirement on the policy contents), the hold on every student route, and the rule of its `frontend-session-auth` delta that no consent data is shown outside the consent screen. The same sentence in the policy text and its item that withdrawal needs help change in Pull Request 1.

### E8. Backups and logs
**Recommended: document, add nothing.** A deletion does not rewrite backups, dead tuples or the write-ahead log (as TD-029), and restoring a backup brings deleted accounts and withdrawn consents back. Application logs keep account identifiers; the database server log may hold values from failed statements (not verified). The operations guide states that after a restore the deletions and withdrawals logged since the backup must be applied again, which is only possible while those logs exist. Retention periods are owner inputs (placeholders of the policy). Alternative: a table of erased identifiers; rejected, it is more data and a restore would roll it back too. The deletion and the withdrawal are logged **after** the commit succeeds, because a replay from a line written before a refused commit would delete a live account; replaying needs the migrator or administrator identity; container logs are lost when the container is recreated.

### E9. Unused CLI privileges (TD-058; approved, privilege)
TD-058 asks the next change that touches privileges to remove `SELECT` and `DELETE` on `conversations` and `SELECT` on `messages` of the CLI role unless an erasure command uses them. This change adds none. **Approved: remove them.** Alternative: leave them and keep TD-058 open. Verified on a disposable cluster with the grants removed from a copy: role-bound suites 455 passed, API and ingestion tests under the production roles 540 passed, `db-verify` without findings, `create-teacher` and `seed` work, the CLI role is refused on `conversations` and `messages`. The only failing test is the one that lists those three `GRANT` statements; that test and the inventory exemptions that name the grants must be updated.

### E10. Policy draft
**Recommended: update the draft's text** (account deletion and withdrawal become self-service; say what survives) and keep version `2026-10-v1`, as no real person has accepted it (D6 of `privacy-consent-ui`). The owner approves the Spanish copy. A new version would hold every student at the consent screen again.

### E11. Delivery
**Recommended: one change, two Pull Requests**: withdrawal with the account page, then account deletion. TD-064 mentions two changes; one change keeps the shared page and copy together.

### Concurrency
- **Chat store step:** after its advisory lock it takes a shared row lock on the user and reads consent under it, so a withdrawal or deletion either waits (and the deletion then removes the turn) or is seen and the turn refused; no user row answers 401. The lock needs no privilege beyond the consent columns.
- **Consent writes (review M2, verified):** accepting and withdrawing first re-read the row locked `FOR NO KEY UPDATE` (excludes each other and the chat's shared lock without blocking inserts that only reference the user), ignoring what was loaded at authentication; otherwise a withdrawal can answer 200 and leave a concurrent acceptance in force, or an acceptance can hide a withdrawal. No row answers 401.
- **Before the provider call** consent is read once more, narrowing the window left by the wait for the embedding. It is a short read of its own, off the event loop, whose session is released before the call, so that no pooled connection is held during generation. A question already sent is not recalled.
- **Chat read phase:** when enrolment or conversation is not found, the account is checked first, so a deleted account gets 401 rather than 403 or 404.
- **Deletion:** zero rows gives 401 (two requests at once); the password is verified before the delete and without a lock, and the delete does not depend on the hash read; the 409 comes from the subject foreign key violation of the delete itself, not from a count taken earlier.
- **Other writes that fail today** when the account disappears: consent (stale row, covered above) and creating a subject (foreign key). Enrolment is already mapped.
- Both new writes commit before responding (TD-039).
- **Deadlocks are not ruled out.** The 150-round runs created message sources without chunks and no documents, so deleting a document, or a subject the student had left (which update sources), was not exercised. A deadlock would surface as 503; these races need tests with real chunks.

### Implications
Prompt injection: no model input changes. Data leakage: no response gains another person's data; errors and logs carry no values. Error handling follows `docs/backend-standards.md`.

## Risks / Trade-offs

- [Irreversible deletion with a stolen token and the password] → short token life, password check, per-account limit (E4).
- [A restore resurrects data] → documented procedure; not enforced by software.
- [No one but the superuser or migrator can erase for a person who cannot sign in, once E9 is applied] → to be recorded in TD-064 (task 8.10).
- [Statistics reveal a departure] → switches off; condition of enabling (TD-069).
- [A defect deletes the wrong account] → id only from the token, negative tests, independent review.
- [Code and database out of step] → the new column is read on every authentication: running the new code on a database without `0010` breaks sign-in. The development stack mounts the working tree, so updating it needs the migration first.
- [Legal sufficiency] → not assessed; deleting the account also deletes the consent evidence, which needs a lawyer's opinion.

## Migration Plan

`0010` adds the two columns; `db-migrate` applies the grants and `db-verify` checks them. Verified only on disposable databases. No persistent database is touched without a separate authorisation and a verified backup. Reverting the code needs no data step. A schema downgrade loses the withdrawal evidence, so the operator exports it first if it must be kept (restricted location, stated retention; a later account deletion must remove it there too). Order: stop the API and the worker first (the new code on a schema at `0009` breaks sign-in); if the schema is to be downgraded, run the downgrade **with the new code, before** reverting it. If only the code is reverted, the earlier release's migration step does not know revision `0010`, and the backend service waits for that step to succeed, so a plain `docker compose up` of the earlier release would not start the API; its `db-verify` would also report the extra column grants. Task 1.2 verifies this on a disposable database and the operations guide gives the exact procedure. After a downgrade and a later upgrade, withdrawn users are shown the "policy changed" wording, because the withdrawal time is gone.

## Open Questions

None that block Pull Request 1. The owner confirms the proposed default of `ACCOUNT_DELETE_RATE_LIMIT` (`5/minute`) before Pull Request 2. The legal placeholders of the policy and the retention periods stay with the owner.
