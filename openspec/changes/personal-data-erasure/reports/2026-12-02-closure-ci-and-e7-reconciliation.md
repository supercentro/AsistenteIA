# Closure of `personal-data-erasure`: CI of `main` and reconciliation of E7

- Both Pull Requests are merged: #43 (consent withdrawal, squash `051e4f83fbed67a5a932c4e8dfcb63a5f4fae4b8`) and #44 (account deletion, squash `e6ea2de1a02e81c8b64e4144abac7ac541d4cc67`). Branches kept.
- Nothing here changes code. No persistent database, no environment of the owner and no Gemini was touched; `0010` and the privilege changes are **not applied to any persistent database**.

## CI of `main` after the last merge (task 8.11)

Run `46929938683` on `e6ea2de`, event `push`, conclusion **success** (https://github.com/supercentro/AsistenteIA/actions/runs/46929938683):

| Job | Step | Result |
|---|---|---|
| backend | Type check (`mypy --strict app tests`) | **PASS**: "no issues found in 342 source files" |
| backend | Unit tests | 2241 passed, 23 deselected, 2 xfailed |
| backend | Integration tests | 1264 passed, 460 deselected |
| privileges | Matrix, inventory and workflow unit tests | 149 passed |
| privileges | Role-bound integration suites | 460 passed |
| privileges | Existing API and ingestion tests under the production roles | 540 passed |
| frontend | Unit and component tests with coverage thresholds | 53 files, 857 passed, 1 skipped |
| frontend | Browser tests against mocked API responses | 44 passed |

The run of `main` after Pull Request 1 (`46897294399` on `051e4f8`) was also green. Local gates and the mutation, real-server and browser evidence are in `2026-12-01-step-4-pr1-verification.md` and `2026-12-02-pr2-account-deletion-verification.md`. `mypy --strict` was blocked on the author's host, ran in the disposable test container and in CI. With this evidence, 8.11 is complete.

## Reconciliation of E7 with `privacy-consent-ui`

E7 (approved 2026-11-30) made the account page reachable by a student held at the consent screen. It widens three statements of the **active** change `privacy-consent-ui` (owner tasks 3.2, 3.3 and 6.6 still open, not archived). That change is **not edited here** (out of scope); this table records what the implemented behaviour is, so that the owner's later update or the archive of `privacy-consent-ui` applies it. The main specs `frontend-session-auth` and `privacy-consent` exist; `frontend-privacy-consent` does not exist in `openspec/specs` yet.

| Statement of `privacy-consent-ui` | Where | Behaviour now (merged) | Proposed wording at its next update |
|---|---|---|---|
| "Not accepting leaves only sign-out and the policy": the student can read the policy and sign out and reaches no other route | `specs/frontend-privacy-consent/spec.md`, requirement of that name | A held student can also open "Mi cuenta" (link on the consent screen and in the navigation): withdraw is not offered without a consent, but history deletion and account deletion are. Tests: `AccountPage.test.tsx` (held student reaches `/account`, nothing else), `account-privacy.mocked.spec.ts` | "...read the policy, open the account page and sign out, and SHALL NOT reach any other student route until accepting." |
| The hold from "every student route" | requirement "A student without current consent is held at the consent screen" and `proposal.md` | `/account` is outside the consent gate and inside the application shell; every other student route still redirects to `/consent` (`App.tsx`, `consentGate` tests) | "...from every student route except the account page." |
| "No other consent data outside the consent screen" | `frontend-session-auth` delta, scenario "Consent fields drive only the consent gate" | The account page reads the **stored profile** from the API (not the session copy) and shows the recorded version or that the consent was withdrawn; the consent screen reads it for its wording | "...shows no other consent data outside the consent screen and the account page." |
| Policy contents ("what is stored... how conversations are deleted", rights, what cannot be done without help) | requirement on the policy contents | Policy draft text updated in Pull Requests 1 and 2: withdrawal and account deletion are self-service on "Mi cuenta"; deletion removes the account, its enrolments, conversations and consent evidence; backups and technical records are not modified; a teacher with subjects needs help; version `2026-10-v1` kept (D6, nobody real accepted it) | "...states that the consent can be withdrawn and the account deleted on the account page, what each removes and what it does not." |

The same sentences in the Spanish copy are already changed in `frontend/src/lib/strings.es.ts` and approved by the owner (2026-12-02). The `frontend-app-shell` delta of this change already modifies the navigation requirement.

## Residual risks (unchanged; none closed here)

TD-085 (new), TD-084 and TD-072 stay open; TD-058 resolved by Pull Request 2. Pending owner decisions: `docs/backend-standards.md` and `readme.md`. Not rehearsed: the Compose upgrade and the restore statement. Before the code of either Pull Request takes traffic on a persistent database: `python -m app.cli db-migrate` (migration `0010`, `DELETE` on `users`, three CLI grants removed) and a clean `db-verify`, with its own authorisation and a verified backup.

## Before archive (not done here)

Sync of the delta specs of this change to the main specs (`/opsx:sync`, separate authorisation), the owner's decision on the two documents above, and the lessons-learned entry if wanted.
