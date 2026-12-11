# Proposal

> **PR 1 of 2** of the observability dashboard. The owner approved B1 to B8 and authorised the implementation on 2026-12-10, on disposable environments only. Published through Pull Request #77, merged into `main` as `590ef9f` on 2026-12-11 with the CI of `main` green. No migration was applied to a persistent database and no administrator account was created by this work. PR 2 is the change `llm-usage-dashboard`.

## Why

The dashboard must be visible only to an administrator, and no such account exists: `user_role` holds `teacher` and `student`. Adding a third role is an authorization change in its own right, and several places treat "not a teacher" as a student. It is delivered and reviewed before anything is built on it.

## What Changes

- Account role `admin`, created only by the command `create-admin`.
- The same sign-in, token and rate limit as every account; the role is read from the database on each request.
- An administrator reaches **no** course data: no subject, document, topic, enrollment, conversation, chat, preference or activity figure.
- Every API route is classified by the roles it admits, and a test fails when a route is added without a classification.
- The interface gives an administrator an empty home with sign-out, and requests nothing else.

Out of scope: any metrics endpoint or screen (PR 2); managing users, subjects or documents; promoting an existing account; multi-factor sign-in; deleting accounts by command.

**Scope:** outside the MVP until now; recorded in `base-standards.md` §8 with the owner's authorisation of 2026-12-10.

## Capabilities

### New Capabilities
- none

### Modified Capabilities
- `role-based-access`: the `admin` role, how its accounts are created and what it cannot reach.
- `subject-management`: an administrator is refused the subject list and detail.
- `frontend-app-shell`: navigation and home of an administrator.
- `frontend-session-auth`: where each role lands after signing in, and the routes by role.

## Impact

- **Authorization and isolation:** new role; deny by default on every existing route.
- **Personal data:** the administrator's own name and email, handled by the existing account operations.
- **External services:** none.
- `docs/api-spec.yml`: `admin` in the user role; `403` on `GET /subjects` and `GET /subjects/{subject_id}`. `docs/data-model.md`: enum value. Generated frontend types change.
- Migration `0013`. No change to database privileges: the command-line role can already insert a role; the application role still cannot.

## Dependencies

None open (stage A is merged, `2564827`). PR 2 depends on this one being merged and archived.
