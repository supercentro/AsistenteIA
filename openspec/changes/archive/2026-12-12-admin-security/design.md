# Design

## Context

Observed in `main` at `68ebca6` (read only):

- **Token:** HS256 JWT with `sub`, `iat`, `exp`, `iss`, `aud`; 60 minutes by default (`JWT_EXPIRE_MINUTES`, up to 1440); no `jti`, no version, no logout, no refresh endpoint (`core/security.py`, `core/config.py`).
- **Request path:** `authenticate()` decodes the token and then **loads the user row on every request**; the role comes from that row (`api/deps.py`). A deleted user is refused. This is the natural place for a revocation check that costs no extra query.
- **Login:** password only; unknown email spends the same Argon2id work (`verify_dummy`); the limiter is in memory per process and per client address (TD-002).
- **Accounts:** `create-teacher` and `create-admin` only insert (`UserAdminService`). Nothing resets a password, disables or deletes an account from the CLI; the CLI database role has `INSERT` and `SELECT` on `users` and no `UPDATE`/`DELETE`. The application role updates only the four consent columns and may delete its own row (`db_privileges.py`).
- **Frontend:** token and profile in memory only (TD-019); the session ends at expiry; 401 ends it once.
- **Contract owners:** `docs/api-spec.yml`, `docs/data-model.md`, privilege matrix in `app/db_privileges.py` verified by `db-verify`.
- **Environment:** the owner's local stack is at migration `0013`; any new migration needs its own controlled upgrade (backup, rehearsal on a disposable database), as done for `0013`.

## Goals / Non-Goals

**Goals:**
- A stolen password or a stolen token is not enough to act as an administrator for long.
- The operator can recover, disable and sign out an administrator without SQL.
- Existing restrictions of `admin` and the behaviour of teachers and students stay exactly as they are.
- Smallest mechanism that closes TD-097; every new failure path is generic and leaves no sensitive trace.

**Non-Goals:** MFA for other roles, passkeys, email/SMS, recovery codes, self-service reset, an admin UI for administrators, refresh tokens, a sessions table, a distributed limiter, moving the token out of memory, production deployment. See "Alternatives".

## Decisions

Decisions marked **(approval)** are architecture- or privilege-affecting and need the owner's explicit approval before `/opsx:apply` (rule `design` of `openspec/config.yaml`).

### AS-1 Scope **(approval)**
MFA applies to `admin` only. Revocation (`tv`) and `POST /auth/logout` apply to **all roles** because the check lives in the shared `authenticate()` and a role-specific path would be extra code and a place to forget. Teachers and students otherwise sign in exactly as today.
*Alternative:* admin-only revocation. Rejected: it needs a role branch in the hottest path and leaves teachers and students with the same gap (TD-019 aside).

### AS-2 Factor: TOTP provisioned by the operator **(approval)**
TOTP (RFC 6238, SHA-1, 6 digits, 30 s step, window of ±1 step) implemented with the standard library (`hmac`, `hashlib`, `compare_digest`), tested against the RFC 6238 vectors. **Enrollment is a CLI command** (`admin-mfa-enroll`) that prints the `otpauth://` URI and the Base32 secret once; the API only verifies. This removes the enrollment endpoint, its unauthenticated window and the enrollment screen.

| Option | Strength | Cost / risk | Verdict |
|---|---|---|---|
| **TOTP, operator-provisioned, stdlib** | stops password-only and stolen-password cases; works offline with any authenticator app | not phishing-resistant; secret handled once on the operator's terminal | **Recommended** |
| TOTP with `pyotp` | same | one more pinned dependency for ~25 lines | Acceptable alternative |
| TOTP with API enrollment (QR in the browser) | self-service | new endpoints, state machine, screen, an enrollment window to attack | Rejected: disproportionate for one-to-few admins |
| WebAuthn / passkeys | phishing-resistant, strongest | `py_webauthn`, origin/HTTPS rules, new tables and UI, local-dev friction | Rejected for now; revisit when real administrators exist |
| Email or SMS codes | familiar | no mail infrastructure, new external service and personal data | Rejected |
| Network control only (VPN, IP allow-list) | no code | not an application control; none exists in this repo | Compensating control, not a substitute |
| Do not enable administrators in production; use `llm-usage-report` (CLI) | zero risk added | no web dashboard | Valid fallback if this change is not approved |

### AS-3 Secret storage: derived, not stored **(approval)**
The secret of an account is `HMAC-SHA256(MFA_MASTER_KEY, "mfa-v1" ‖ user_id ‖ generation)` truncated to 20 bytes. The database stores only an integer `mfa_generation` (NULL = not enrolled); a reset increments it. A database dump therefore contains no second-factor secret.
*Alternative:* store the secret encrypted (Fernet/AES-GCM with an app key): needs the `cryptography` dependency, key rotation logic and a column that holds secrets.
*Trade-off accepted:* one key (`MFA_MASTER_KEY`, read only through `core/config.py`, validated at startup like `JWT_SECRET`) protects all second factors, so its leak plus a stolen password defeats MFA; losing or rotating it invalidates every enrollment (re-enroll by CLI). With few administrators and a password still required, this is the proportionate choice; recorded as residual debt.

### AS-4 Revocation: per-user `token_version` **(approval)**
New column `users.token_version int not null default 0`; claim `tv` in every access token; `authenticate()` rejects `tv != users.token_version` (missing claim = 0, so tokens issued before the deployment keep working until a revocation). Logout, password reset, factor reset, disabling and `admin-revoke-sessions` execute `UPDATE … SET token_version = token_version + 1`.

| Option | Verdict |
|---|---|
| **Per-user version** | **Recommended**: no extra query, works across processes and restarts, revokes all tokens of the account (which is what a compromise needs) |
| `jti` denylist table | Per-token granularity not needed; adds a query per request, a purge job and growth |
| Server-side sessions / opaque tokens | Redesign of every client and test; disproportionate |
| Short expiry only | Leaves the window of TD-097 open; kept as an additional measure (AS-6) |

Comparison is exact (`!=`), so a token minted before an increment is refused even within the same second; no clock is involved.

### AS-5 Login flow for administrators **(approval: API contract)**
`POST /auth/login` returns a discriminated body: today's `TokenResponse` for teacher/student; for `admin` a `MfaChallengeResponse { mfa_required: true, challenge, expires_in }` where `challenge` is a JWT with its own audience (`<aud>-mfa`), `typ` `mfa-challenge`, 5 minutes, carrying `sub` and `tv`. `POST /auth/mfa/verify { challenge, code }` returns a `TokenResponse` carrying `amr: ["pwd","otp"]`. `authenticate()` requires `amr` to contain `otp` for an `admin` and rejects challenges (wrong audience) as access tokens; the verify operation rejects access tokens. An unenrolled administrator gets the generic login 401, so nobody holds a token without the factor. Same 401 body and equal work (a dummy verification) for every failure.

*Replay:* `UPDATE users SET mfa_last_step = :step WHERE id = :id AND (mfa_last_step IS NULL OR mfa_last_step < :step)`; zero rows → refused. This is atomic across processes.
*Brute force:* per-account `mfa_failed_count` and `mfa_locked_until` in the database (the in-memory limiter of TD-002 stays as an outer layer per address). Defaults: 5 failures → 15 minutes lock, counters reset on success; verification of a locked account does not even compute the code. The lock is an availability risk for the administrator (accepted: the operator can clear it with `admin-revoke-sessions`/`admin-enable`).

### AS-6 Administrator token lifetime
`ADMIN_JWT_EXPIRE_MINUTES` (default 15, 1–60). There is no refresh: when it ends the administrator signs in again with both factors, which the frontend already does at expiry. `expires_in` reports it.

### AS-7 Recovery, disabling and no off switch **(approval)**
Operator-only CLI commands (same Argon2id, length, control-character and generic-output rules as `create-admin`): `admin-reset-password`, `admin-mfa-enroll`, `admin-mfa-reset`, `admin-disable`, `admin-enable`, `admin-revoke-sessions`. Each accepts only role `admin`; "wrong role" and "no such account" give the same message. Disabling is a soft state `users.disabled_at timestamptz null`: reversible, keeps the audit trail, avoids hard `DELETE` rights for the CLI. There is **no setting that turns the second factor off** (a switch would be the bypass); tests use the same flow with a known key. Recovery of a lost authenticator is `admin-mfa-reset` + `admin-mfa-enroll` by whoever holds the CLI credential; **no recovery codes and no self-service**, because the operator is the trust anchor of this project. Loss of the last administrator is recovered with `create-admin`.

### AS-8 Schema and privileges **(approval: privileges)**
Migration `0014` (with `downgrade`) adds to `users`: `token_version`, `disabled_at`, `mfa_generation`, `mfa_last_step`, `mfa_failed_count`, `mfa_locked_until`. Column-level grants in the existing matrix: the application role gets `UPDATE` only on `token_version`, `mfa_last_step`, `mfa_failed_count`, `mfa_locked_until`; the CLI role gets `UPDATE` only on `password_hash`, `token_version`, `disabled_at`, `mfa_generation`, `mfa_failed_count`, `mfa_locked_until`; nobody gains `UPDATE` on `role`, `email` or (application role) `password_hash`; the worker stays without access to `users`. New columns follow the `FetchedValue()` pattern so inserts need no new `INSERT` grants. Test under the real roles; `db-verify` and `alembic check` clean; the downgrade drops the columns.
*Refinement at implementation (PR-1, 2026-12-11; narrows, needs no extra authorisation):* migration `0014` adds only `token_version` and `disabled_at`, with the grants those two need (application role: `UPDATE` on `token_version`; CLI role: `UPDATE` on `password_hash`, `token_version`, `disabled_at`). The four factor columns (`mfa_generation`, `mfa_last_step`, `mfa_failed_count`, `mfa_locked_until`) and their grants move to **migration `0015` in PR-2**, so that PR-1 grants nothing that PR-1 does not use and no factor schema exists before the factor does. The sentence "Migration `0014` adds six columns" above and the `database-roles` delta describe the state after both PRs.
*Pattern note:* this is the first time the application role may write on a security column that is not consent; the mutation check for the task must show that removing the version check or a grant makes a test fail.

### AS-9 Frontend
Second step on the sign-in screen when the login answer has `mfa_required`; challenge and code only in component state; strings in the single i18n location; sign-out calls `POST /auth/logout` first and clears the session regardless of the result. No new route, no storage. Playwright Test E2E: administrator two-step sign-in with a code computed from the test key, wrong code, expiry.

### AS-10 Delivery
One change, delivered as two pull requests so each review stays small: **PR-1** revocation, disabling and recovery commands (groups 1–4, migration included); **PR-2** MFA backend and frontend (groups 5–8). TD-097 closes only when both are merged and the adversarial review has no open blocker or major finding. The local stack upgrade to `0014` is a separate owner-authorised procedure after PR-1 (backup, rehearsal, grants, `db-verify`).

## Alternatives not chosen (summary)
Passkeys, email/SMS, API enrollment, encrypted secret storage, `jti` denylist, sessions table, refresh tokens, recovery codes, admin-only revocation, deleting the account instead of disabling it, a switch to turn MFA off. Reasons are in the tables above.

## Risks / Trade-offs

| Risk | Control / residual |
|---|---|
| TOTP is phishable and the secret passes through the operator's terminal | stated; passkeys listed as the next step; one-time display; never logged |
| `MFA_MASTER_KEY` leak or loss | startup validation, `.env` only, documented rotation = re-enrollment; residual TD |
| Per-account lock lets an attacker with the password lock an administrator out | accepted (availability over takeover); operator clears it; password still needed to even try |
| A first-class security column writable by the application role | column-level grants, tests under the real role, `db-verify`, mutation check |
| Existing tokens survive until the first revocation | missing `tv` = 0; 60-minute maximum; documented in the deployment note |
| Time skew between authenticator and server | window ±1 step; document NTP; no wider window |
| In-memory token (TD-019) still exposed to XSS | unchanged; 15-minute administrator lifetime reduces it |
| In-memory limiter (TD-002) per process | DB-backed counters protect the factor; the limiter remains an outer layer |
| Revocation check added to every route for all roles | exact-equality compare on the loaded row; a regression test for each role and a mutation check |
| Mistakes lock the owner out (no administrator can sign in) | `create-admin` is always available; runbook with order of commands; rehearsal on a disposable database before the local upgrade |
| The new migration breaks the owner's local stack | separate controlled upgrade with backup (as for `0013`); `downgrade` rehearsed |
| API contract change breaks clients | only administrators see the new body; contract updated in the same PR; the frontend is the only client |

## Residual debt to register on archive
Proposed entries in `docs/technical-debt.md` (numbers assigned at archive): TOTP is phishable (passkeys later); a single derived-key master (`MFA_MASTER_KEY`); no recovery codes or self-service (operator-only); an administrator can be locked out by an attacker holding the password; revocation is all-or-nothing per account. TD-097 itself is closed or narrowed with a link to this change.

## Decisions recorded by the owner (2026-12-11)

AS-1 to AS-10 approved as written, with these explicit answers to the open questions:

- Administrator token: **15 minutes** (AS-6 default confirmed).
- TOTP: **Python standard library** (no `pyotp`).
- Revocation: **`token_version`** (AS-4).
- Recovery and account administration: **only by the CLI** (AS-7); no API or UI for it.
- Delivery: **two pull requests** (AS-10). Logout of every role wired into the UI: yes, in PR-2.

Compatibility check before implementing PR-1 (no extra authorisation and no contradiction found):

- **AS-6** (`ADMIN_JWT_EXPIRE_MINUTES`, the administrator lifetime, with no refresh) has no task in groups 1 to 4. It is issued together with the challenge flow, so its setting, its startup validation and its scenario are in **PR-2** (tasks 5.1 and 5.4). Until PR-2 an administrator still signs in with the password alone and receives the general lifetime; no administrator exists in production, so the window is the one already recorded in TD-097.
- **AS-9** (frontend) is entirely **PR-2** (group 6), including the call to `POST /auth/logout` on sign-out. PR-1 adds only the backend operation; until PR-2 the sign-out button still clears the in-memory session without revoking the token.
- The login of an administrator, the second factor, the challenge and `amr` are **not** implemented in PR-1; the scenarios of the delta specs that describe them are verified in PR-2.
