# Proposal

> **PR 2 of 2.** Planned on 2026-12-10 (the owner approved B1 to B7); implementation authorised on 2026-12-11, with the navigation link added that day. It depends on the change `admin-role` (PR 1, merged and archived). Stage A, `llm-usage-metering`, is merged and archived (`2564827`).

## Why

Model usage is recorded but can only be read with a command. The owner wants a visual view of it, for administrators only.

## What Changes

- One aggregated, read-only endpoint for the role `admin`.
- One screen: indicators, charts, date and model filters, budget status.
- A link to that screen in the navigation of an `admin`, only with the interface setting on.
- The application database role gains read access to the figures (today it only inserts).
- A server setting and an interface setting, both off by default.

Out of scope: figures per student, teacher, subject or conversation; stored records; question or answer text; editing prices or budgets; blocking the chat on budget; export; alerts by mail; chart or other new dependencies; changes to what is recorded; the role itself (PR 1).

**Scope:** recorded in `base-standards.md` §8.

## Capabilities

### New Capabilities
- `llm-usage-dashboard`: who sees the aggregated figures, what is shown, with which filters and budget states.

### Modified Capabilities
- `llm-usage-metering`: the application role may read the records, only to serve aggregates.
- `frontend-app-shell`: the navigation of an `admin` may offer the usage screen.

## Impact

- **Authorization:** one new operation for `admin`; classified in the route table of PR 1.
- **Personal data:** none in the figures; day totals only.
- **External services:** none.
- `docs/api-spec.yml`: one path. `docs/data-model.md`: grant. No migration.

## Dependencies

1. `admin-role` merged and archived.
2. To show data in an installation: migration `0012` applied and `LLM_USAGE_METERING_ENABLED=true`, both needing the owner's authorisation. Development and tests use fictitious rows in disposable databases.
