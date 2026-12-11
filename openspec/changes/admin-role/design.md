# Design

## Context

Read from `main` at `2564827`.

- Routes with a role guard (`require_teacher*`, `require_student*`, `authorize_upload`) refuse a third role already, because they compare with one role.
- Six operations only require a session: `GET /subjects`, `GET /subjects/{subject_id}`, `GET /users/me`, `POST` and `DELETE /users/me/consent`, `DELETE /users/me`.
- `SubjectService.list_visible` and `get_visible` send every non-teacher to the student queries. `chunk_repository` already returns nothing for another role. Enrolling requires the stored role `student`.
- The frontend sends every signed-in user to `/subjects` (`DEFAULT_HOME`).

## Goals / Non-Goals

**Goals:** a role that can sign in and reaches nothing but its own account, proven route by route.

**Non-Goals:** see the proposal.

## Decisions

Approved by the owner on 2026-12-10: B1 (scope), B2 (value `admin` in `user_role`), B3 (created only by command), B7 (nothing else).

### Where the refusal is

The two subject reads get an explicit guard for teacher or student, and the service branches name both roles and refuse any other (deny by default). The remaining guards need no change.

### What an administrator may call

Sign-in and the three operations on its own account (`GET /users/me`, consent, `DELETE /users/me`), unchanged. They expose and change only the caller's row. **B8, approved by the owner on 2026-12-10** (only the operations on its own account: profile, consent and deletion, with the current controls): keeping `DELETE /users/me` open is how an administrator account is removed (no new privilege; the account page does not offer it).

### Classification test

A test reads the routes of the running application and compares them with a table of the roles each admits. An administrator token is sent to every route; only the ones listed above may answer otherwise than 401 or 403. A new route that is not in the table fails the test.

### Migration `0013`

`ALTER TYPE user_role ADD VALUE 'admin'` (not used in the same transaction, which PostgreSQL forbids). Downgrade: refuses while an `admin` account exists; otherwise recreates the type without the value, keeping the column default `student` and the column privileges.

### Command

`create-admin` with the same input rules as `create-teacher` (password by prompt or standard input, never an argument, never printed; existing email changes nothing). `seed` creates no administrator and there is no default account.

## Risks / Trade-offs

| risk | control |
|---|---|
| An existing branch gives the admin student behaviour | deny by default, classification test, mutation check |
| Privilege escalation through the API | the application role has neither `INSERT` nor `UPDATE` on `users.role`; test under the real role |
| Weak administrator password; no second factor | same Argon2id, length rule and login rate limit; open technical debt to evaluate before production, not accepted for deployment |
| A stolen token reaches the figures until it expires | same expiry as every token; the role grants no write and no course data; technical debt |
| The CLI credential can create an administrator | it already creates teachers; held only by `.env.cli` |
| An earlier release fails to read an `admin` row | roll back by removing admin accounts and downgrading with the newer image |
| `up --build` applies pending migrations without asking | warning already in `development_guide.md`; disposable databases only |

The references to the role model in `backend-standards.md`, `readme.md` and `openspec/config.yaml` are updated in this change (authorised on 2026-12-10).

## Migration Plan

`db-migrate` (0013), `db-verify` clean, `create-admin` only where wanted. Disposable databases only until the owner authorises a persistent one with a verified backup.

## Open Questions

- Multi-factor sign-in for administrators: to be evaluated before any administrator is enabled in production (technical debt, **not** accepted for deployment).
