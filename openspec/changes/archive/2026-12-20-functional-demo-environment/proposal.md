## Why

The `[PRUEBA]` scenario (change `functional-test-scenario-data`) lives in the owner's persistent database with all its activity in one week, so the teacher aggregates (weekly series, topics, signals) cannot be seen at full strength until weeks pass, and the real clock cannot be changed. The owner needs to see and try every functionality, with its different states, now. A separate, disposable environment holding a copy of the synthetic scenario with four closed historical weeks does that without touching the persistent data.

## What Changes

- A reusable script (`reports/evidence/demo/demo-stack.sh`, with `purge.sql` and `spread.sql`) that builds, starts, stops and removes an isolated demo: own network, own PostgreSQL volume, own secrets, web on `127.0.0.1:15173`, API on `127.0.0.1:18000`.
- Data come from ONE read-only dump of the persistent database (data only, piped, no file) loaded into a freshly migrated schema, and purged before any service starts: only the two `[PRUEBA]` subjects and the 14 synthetic accounts remain.
- The activity, attempts and dates of the copy are spread over the four weeks that ended before the last closed Sunday (UTC), respecting eligibility, ordering and the minimum group; answers receive the citation markers of their stored sources so topics and signals have content.
- New demo logins (one random password in a file outside the repository), the substitute model, no provider key; all twelve switches available (dashboard optional through `admin`).
- A usage guide and an execution report. No application code, standard, skill, hook or workflow is changed.

## Capabilities

### New Capabilities
- `functional-demo-environment`: an isolated, disposable, reusable demo of the synthetic scenario with four closed weeks.

### Modified Capabilities
None.

## Impact

Documentation and evidence under this change only. Docker objects labelled `purpose=eav-demo` are created outside the repository and removed by `down`. The owner's stack on 5173/8000, its database and worker, the stage B evidence and the persistent data are only read once (the dump). Real students, Gemini and operational credentials are not involved.
