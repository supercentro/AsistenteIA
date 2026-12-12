# Proposal: admin-security

## Why

TD-097 (opened by change `admin-role`) records that an administrator account has **a password as its only factor**, that a stolen token stays valid until it expires (no revocation), and that a lost or compromised account can only be removed with SQL by the database administrator. The register states that it is **not accepted for deployment**: it must be evaluated before any administrator is enabled in production. The observability of model usage (`llm-usage-dashboard`) is implemented, archived and validated locally, so this is the one blocker left between that feature and a production administrator.

## What Changes

Proportional to a single-operator academic project: no external identity provider, no email service, no new infrastructure.

- **Second factor for administrators only (TOTP, RFC 6238).** The operator provisions it with the CLI (`admin-mfa-enroll`); the API only *verifies* codes. `POST /api/v1/auth/login` for an `admin` answers with a short-lived challenge instead of an access token; the new `POST /api/v1/auth/mfa/verify` exchanges challenge plus code for the access token. An administrator without an enrolled factor cannot obtain any token (fail closed). Teachers and students sign in exactly as today.
- **Effective revocation of tokens, for every role.** A per-user `token_version` is carried in the token (`tv`) and compared with the row that `authenticate` already loads on every request, so revocation costs no extra query. It is bumped by logout, password reset, factor reset and disabling. New `POST /api/v1/auth/logout` revokes the caller's tokens.
- **Shorter administrator tokens.** A separate lifetime for `admin` tokens (default 15 minutes, no refresh), because the role has no use for a long session.
- **Recoverable and removable administrators, by the operator.** New CLI commands `admin-reset-password`, `admin-mfa-reset`, `admin-disable`, `admin-enable` and `admin-revoke-sessions`, so no SQL is needed. Disabling is a soft state (`disabled_at`): reversible, keeps the audit trail, and a disabled account is refused at login and on every token with the same generic 401.
- **Replay and brute-force limits for the second factor.** A code is accepted once (`mfa_last_step`), a per-account failure counter with a temporary lock lives in the database (the in-memory limiter of TD-002 is per process and cannot protect a six-digit code on its own).
- **Existing restrictions unchanged.** An administrator still reaches only its own account and the operations declared for `admin`; every course route still answers 403; the role is still read from the database on every request; `create-admin` still is the only way to create one.
- **Migration `0014`** (with a working `downgrade`) adds the columns and the column-level grants. A new migration also means the owner's local stack needs a **separate, controlled upgrade** (backup, rehearsal) before it can run this code; that is not part of this change.

### Out of scope (and why)

- MFA for teachers and students: no privilege justifies it today; the revocation mechanism is shared, MFA is not.
- WebAuthn / passkeys, SMS or email codes, recovery codes, self-service password reset, an admin UI to manage admins: each adds a surface larger than the risk it removes at this scale (alternatives and reasons in `design.md`).
- Refresh tokens, a sessions table, a token denylist (see `design.md`, decision AS-4).
- Moving the token out of memory (TD-019), a distributed rate limiter (TD-002), roles beyond `admin`.
- Production deployment: no production exists; this change only removes the blocker.

Stays inside the approved MVP (`docs/base-standards.md` section 8: authentication and role-based authorization). Extending revocation to all roles and the new endpoints are flagged for the owner's approval in `design.md`.

## Capabilities

### New Capabilities

- `admin-account-security`: the second factor of administrators, the operator commands that recover, disable and revoke them, and the limits of the factor.

### Modified Capabilities

- `user-authentication`: tokens become revocable (`tv`), disabled accounts are refused, `POST /auth/logout` and the two-step login for `admin` are added. Existing requirements keep their text; the new ones are ADDED and state that the login of a non-administrator is unchanged.
- `database-roles`: column-level grants for the new columns (privilege matrix), still applied atomically with the migration and checked by `db-verify`.
- `frontend-session-auth`: the sign-in screen asks for the code of an administrator and the logout calls the backend.

## Impact

- **Authorization / isolation:** `authenticate` gains two refusals (disabled account, stale `tv`); no role gains access. The application database role gains `UPDATE` on three or four **new** `users` columns only (never `role`, `password_hash`, `email`); the CLI role gains `UPDATE` on named columns. Both go through the existing matrix and `db-verify`.
- **Personal data (GDPR):** the second factor derives from a server key and the user id; nothing new is stored about course activity, no email or phone is collected. Account deletion (`DELETE /users/me`) keeps working for administrators.
- **External services:** none. No Gemini, no email, no paid service. No new runtime dependency is proposed (TOTP with the standard library, checked against the RFC 6238 vectors); `pyotp` is an alternative listed for approval.
- **Contracts:** `docs/api-spec.yml` (login response union, `POST /auth/mfa/verify`, `POST /auth/logout`), `docs/data-model.md` (`users` columns, grants), `docs/development_guide.md` (CLI commands, runbook, new settings), `.env.example` (new settings with placeholders). `docs/technical-debt.md`: TD-097 closed or narrowed when the change is archived; new residual entries (see `design.md`). No change to `readme.md` or `prompts.md`.
- **Frontend:** sign-in second step, i18n strings in the single constants location, logout call; a Playwright E2E for the administrator sign-in.
- **Reviews:** the change touches authentication, authorization and personal data: independent `adversarial-review` is mandatory before archive (`docs/base-standards.md` section 9.8).
