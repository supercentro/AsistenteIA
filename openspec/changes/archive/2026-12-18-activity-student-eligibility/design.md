## Context

See `proposal.md` (Why). F8 (TD-071) needs a party other than the teacher to decide which accounts count as real students. What the code offers today, read on `main` at `8778d9b`:

- Registration is public and creates students only; teachers and administrators are created by the operator CLI (`python -m app.cli`), which runs with its own database role (`CLI`) and is not reachable over HTTP.
- The CLI role is **guarded**: the trigger `operator_guard_users` refuses any change of a `users` row that is not an administrator (`app/db_admin/guards.py`), and `operator_audit_users` writes `operator_audit_events` for what the CLI role writes. The privilege matrix (`app/db_privileges.py`) gives it column grants on `users` for administrator operations only. `db-verify` and the `privileges` CI job compare the live database with that matrix.
- A teacher's aggregates count students in two places: `ActivityRepository._scoped` (used by `questions` and `answers`, and through them by the topic ranking) and `SignalRepository._scoped`, both joining `Enrollment`, plus `ActivityRepository.enrolled_count`. `MessageRepository.citation_details` also joins `Enrollment` but is a student-owned read and is not an aggregate.
- Whole-week windows, the marker `subjects.last_unenrolment_at` and "ended weeks only" (changes `activity-privacy-hardening` A2 and A2b) already close the unenrolment and addition forms of F1; they are kept as they are.
- F8 is demonstrated by `tests/integration/test_activity_inference_f8.py` (two tests that pass today, confirming the vulnerability) and by `tests/unit/test_activity_inference_vectors.py` (`test_v2_property_holds_the_real_students_activity_is_not_recoverable`, `xfail(strict=True)`).

## Goals / Non-Goals

**Goals:** make F8 impossible for a teacher acting alone through the application; reuse the CLI, its role, its audit and the existing reads; keep the change small, reversible and testable; leave a single place where the condition "eligible student" is defined, so that later sources of eligibility (invitation, roster, SSO) change who grants it and not how the reads count.

**Non-Goals:** a stronger identity proof (the operator is the trust anchor and verifies out of band); a user interface; the consent filter of TD-072; the other inference risks; any switch or provider change. The proposal lists the rest.

## Decisions

### D1. A separate table, not a column on `users` (approved by the owner on 2026-12-18)
Table `student_metrics_eligibility`: `student_id` uuid primary key, foreign key to `users(id)` `ON DELETE CASCADE`; `approved_at` timestamptz not null, default `clock_timestamp()`. A row means *eligible*; revoking deletes the row.
- **Why:** the guard of `users` refuses the CLI role any change of a non-administrator row. A column `users.metrics_eligible_at` (the owner's default) would need an exception for student rows in that guard and a new column grant for the CLI role: it weakens the property that a leaked operator credential cannot touch student accounts (TD-100). A table leaves `users`, its guard and its audit untouched, and lets the CLI role hold exactly INSERT and DELETE on one table.
- **Alternatives:** (a) column on `users` with a guard exception: smaller migration, weaker guard, rejected; (b) a table with `approved_by`/`source`: the CLI has no user identity to store (the audit keeps the database role), so the extra columns would be empty; they can be added when a second source of eligibility exists.
- **Erasure:** the cascade removes the row with the account; `tests/integration/test_user_references.py` (every reference to `users` has a stated rule) gets the new reference.

### D2. Privileges and audit, in the existing machinery
- Matrix: `APP` SELECT on the table; `CLI` SELECT, INSERT and DELETE; every other role nothing; the migrator owns it. `db-grants` applies it and `db-verify` checks it; the privilege inventory and its tests are extended.
- Audit: a trigger function in `app/db_admin/guards.py`, `AFTER INSERT OR DELETE`, firing only for the CLI role like the others, writes `operator_audit_events` with the operation, `account_id` = the student and `account_role` = `student`. The `operation_known` check is widened in the same migration with two values, `eligibility_add` and `eligibility_del` (both within the 16-character column). Only ids, kinds and times are kept.
- Guard of the new table: none beyond the grants (the CLI role may only insert and delete the row; it cannot change `users`).

### D3. Only the operator CLI; no HTTP, no `admin` extension
Two commands, `approve-student` and `revoke-student`, each taking `--email` or `--emails-stdin` (one email per line, at most 500, all or nothing, line numbers reported for refused lines). A command accepts only an existing account with role `student`; unknown, teacher and administrator get the same refusal. The result and counts go to the operator log line (`_record`), never an email. The `admin` role stays observability only (`docs/base-standards.md` §8); an HTTP endpoint would need its own MFA, audit and scope review and is out of scope.

### D4. One condition, in one helper, applied at the two counting sites
A small module in `app/repositories/` exposes the condition (an `EXISTS` on the eligibility table for the student column, plus the approval time). It is applied in `ActivityRepository._scoped` and `SignalRepository._scoped`; the topic ranking inherits it through `ActivityRepository`. It is **not** applied to student-owned reads, and, after D5 was revised, **not** to `ActivityRepository.enrolled_count`. A unit test compiles the statements of the two sites and fails if one lacks the eligibility table (guards against a further site that forgets it) and asserts that the enrolled count does not reference it; each site has a mutation check.

### D5. The enrolled count does not depend on the eligibility (revised on 2026-12-18 after the independent review, finding F-1; the first version, an eligible-only count, was approved earlier the same day and is replaced)
`enrolled_students` counts every student enrolled in the subject, as before this change. An eligible-only count would let the teacher compare it with the number of accounts it enrolled and learn whether a given account is approved, and when each approval or revocation happened, which is the very information that the eligibility must not reveal (D9). The count is a fact the teacher already knows and it carries no activity. The active count, the weekly figures, the rates, the documents, the topics and the signals still count eligible students only. The cost: "enrolled minus active" mixes the two populations; it was already a residual (TD-069) and the difference now also includes non-eligible accounts, which the teacher cannot tell apart from enrolled students who did not ask. Whether the active count is shown or withheld still depends on the number of eligible active students (the minimum group); that cannot be hidden without hiding the figure, and it is recorded in TD-114.

### D6. Counting starts at the approval (approved by the owner on 2026-12-18)
A message counts only if `message.created_at >= approved_at` of its student. Approving a student then changes no week that had already ended (the week containing the approval is shown only after it ends, A2b), so approval cannot be used to difference a past week. **Alternative:** count the whole history: simpler to read, but approving an account would add its past contribution to weeks already read, which a teacher who learns the date can subtract (the same shape as V1). A revocation removes the student from every week, past ones included; a later approval restarts from its own time. Both effects are recorded as residual risks (a revocation is noticeable between reads, like a student's own erasure). The owner approved this option on 2026-12-18; the full-history alternative is not taken.

### D7. The consent filter of TD-072 is not part of this change
Counting only students with the current policy is a different rule with a different owner decision (TD-072). The helper of D4 is the place where it would be added later.

### D8. Defaults for existing and test accounts
No account is eligible by default. The seed command is unchanged. Tests and the local circuit approve fictitious accounts explicitly, five or more for a figure to appear.

### D9. No frontend change
Withheld figures already render as "insufficient data". The dashboards, the ranking and the recommendations (which are composed in the browser from the aggregates) do not change, and the copy does not mention approval: saying "pending approval" would tell a teacher how many of its accounts are not eligible.

## Risks / Trade-offs

- **The operator approves an account the teacher controls** (error, deception or collusion) → F8 reopens for that account. Mitigation: approve only from an institutional list, verified out of band; the audit shows what was approved and when; the batch output has counts only. A residual, recorded in TD-071.
- **One person is operator and teacher in the MVP** → the separation exists in the code and is proved by tests, not in the organisation. Real separation exists only in a pilot where the institution and the operator are different parties. Recorded.
- **Revoking changes past figures** → the teacher cannot trigger it; noticeable between reads like a student's erasure. Recorded as residual.
- **Availability:** with fewer than five eligible active students every figure is withheld. Mitigation: approve fictitious accounts in batch for tests; real use waits for the institution's list.
- **The eligible set changes who is in a group** → approving a student who joins an existing group changes what a figure contains after the approval, by design and not retroactively (D6).
- **Policy and legal basis:** that the operator approves accounts for statistics is a processing of personal data not described in the privacy policy. Not decided here; recorded as a condition before real students (TD-003, TD-072) and flagged below.
- **The enrolled count would reveal the approvals** (finding F-1 of the review) → it does not depend on the eligibility (D5); a test compares two worlds that differ only in approvals and requires the same `enrolled_students`.
- **The approval time and the message time come from different clocks** (finding F-2): messages carry the transaction start (`now()`), the approval the statement time (`clock_timestamp()`). A question and its answer written around the approval can leave an answer counted without its question, which only skews a rate slightly; a message is never counted before the approval. Accepted and recorded in TD-114.
- **The eligibility is global, not per subject** (question Q-1): an approved student counts in every subject they are enrolled in. Intended: the approval states that the account is a real student of the institution. Recorded in TD-114.
- **A further counting site forgets the condition** → the compiled-statement test (D4) and the review checklist.
- **Audit rows after a downgrade:** see the migration plan.

- **The standards do not mention eligibility** (owner decision of 2026-12-18: no standard is edited) → the rule lives only in OpenSpec (this specification and, once archived, `metrics-student-eligibility`); `docs/data-model.md`, `docs/development_guide.md`, TD-071 and the roadmap point to it, so a reader of the standards alone is sent there by the debt register and the guide.

## Migration Plan

Migration `0019` (database now `0018`): create the table with the foreign key and its cascade; widen `operation_known` of `operator_audit_events`; the privilege grants and the audit trigger are applied by `db-grants` (the migrator), as for the earlier tables. `alembic check` reports no drift; the migration runs on a clean database.
**Downgrade:** drop the table and the trigger, delete the audit rows with the two new operations (they describe a table that no longer exists; documented in the migration and in the report) and restore the narrower check. **Rollback of the code:** the previous code ignores the table; with the table present and the old code, every count would include non-eligible accounts again, so a rollback of the code alone reopens F8 and TD-071 must say so while this change is deployed.
**Local stack:** the database upgrade window of the owner (like `0016` to `0018`) is a separate authorisation and is not part of this change.

## Open Questions

- Policy text and consent: whether students must be told that an operator approves accounts for teacher statistics, and with which wording, is an owner and legal decision tied to TD-003 and TD-072; it does not change the specification or the tasks of this change.
- Whether a second source of eligibility (invitation at registration, E3) should write to the same table; deferred.
- The exact limit of a batch (500 is proposed) can be tuned without changing the specification.
