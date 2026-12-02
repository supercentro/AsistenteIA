# Proposal

## Why

A person cannot withdraw the consent they gave nor delete their account: `DELETE /users/me` is in `docs/api-spec.yml` but not implemented and no database role may delete from `users` (TD-064). The roadmap makes both a prerequisite of any feature that stores more personal data, such as the learning profile of Feature 5.

## What Changes

Three actions that stay separate, each with its own confirmation:

| Action | Removes | Keeps |
|---|---|---|
| Delete conversations (exists today, unchanged) | one or all conversations, their messages and sources | account, consent, enrolments |
| Withdraw consent (new) | nothing | all data; chat is refused until the person accepts again |
| Delete account (contract exists, gains a password; new code) | the account with its consent evidence, enrolments, conversations, messages and sources | subjects, material and other people's data; application logs and backups |

- New operation to withdraw consent, recorded with its time; the accepted version is moved aside as evidence, so that earlier code also refuses the user.
- `DELETE /users/me` implemented, confirmed with the current password: 204; 409 for a teacher who still owns a subject.
- A chat turn in flight is not stored once the withdrawal or the deletion is committed.
- An account page, reachable also by a student who has not accepted the current policy.
- Draft policy text and operations documentation updated, including what deletion does not remove.
- Decisions E1 to E11 of `design.md` are approved for development with fictitious data only. Two Pull Requests: withdrawal first, then account deletion.

## Capabilities

### New Capabilities

- `account-erasure`: a person deletes their own account and what depends on it.
- `frontend-account-privacy`: the page where a person withdraws consent or deletes data, and says what each does.

### Modified Capabilities

- `privacy-consent`: consent can be withdrawn; valid consent requires that it has not been.
- `user-authentication`: the profile includes `consent_withdrawn_at`.
- `conversation-history`: the command-line role loses access to conversations (Pull Request 2).
- `database-roles`: the withdrawal columns are never set on insert.
- `frontend-app-shell`: the navigation includes the account page.

## Impact

- **Scope:** inside the approved MVP (`docs/base-standards.md` §8: deletion of conversations and personal data).
- **Authorization and isolation:** both new writes act only on the caller, identified by the token; no identifier is accepted from the request. Deletion also verifies the caller's password, with a per-account limit.
- **Personal data:** adds a withdrawal time and the withdrawn version; removes data on request. No new purpose, no teacher access.
- **External services:** none. Data already sent to Gemini is not recalled (TD-063).
- **Database:** migration `0010` (two nullable columns) and new privileges of the API role: `UPDATE` of those columns (Pull Request 1) and `DELETE` on `users` (Pull Request 2). Three unused CLI grants are removed (TD-058, Pull Request 2).
- **`docs/api-spec.yml`:** new `DELETE /users/me/consent` and `consent_withdrawn_at` in `User` (Pull Request 1); password body and `403`, `422`, `429`, `500`, `503` for `DELETE /users/me` (Pull Request 2).
- **Settings:** `ACCOUNT_DELETE_RATE_LIMIT` (Pull Request 2).
- **`docs/data-model.md`:** the columns, the privileges, retention and what survives a deletion.
- **Other documents:** `docs/development_guide.md` (backups, restore, grants), `docs/technical-debt.md`.
- **Pending change `privacy-consent-ui`:** its requirement that a student who does not accept can only read the policy and sign out is widened by decision E7. That change is not archived and is not edited here.

## Out of Scope

- Feature 5 or any learning profile.
- Self-service access, rectification or export of data; consent at registration; AAIP registration; controller and processor roles (the rest of TD-064).
- Erasure by an operator for someone who cannot sign in; reassigning subjects; deleting subjects from the interface.
- Erasing backups, database files or logs; recalling data from the provider.
- New rules for teacher statistics (consent filtering, TD-072; the marker rule D-P9f).
- Use with real students: TD-003, TD-063 and the legal review stay.
