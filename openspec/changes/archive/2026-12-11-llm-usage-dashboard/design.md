# Design

## Context

- PR 1 gives `require_admin` and the classification of routes.
- Stage A gives `llm_usage_events`, the pure function `build_report` and the command. Its repository reads whole rows, `id` included, and the budget breaches are text.

## Goals / Non-Goals

**Goals:** smallest path from the stored records to a screen only an administrator can open, with the same figures as the command.

**Non-Goals:** see the proposal.

## Architecture

```
/admin/usage (React, RequireRole ['admin'], interface setting)
  -> GET /api/v1/admin/llm-usage?from=&to=&model=     require_admin, then the setting (404 if off)
       -> usage service: build_report + totals + outcomes + budget status
            -> repository: select of the listed columns (asistente_app)
```

## Decisions (approved by the owner on 2026-12-10)

- **B4:** `SELECT` on `occurred_at`, `model`, `backend`, `outcome`, `http_status`, `attempts`, `latency_ms` and the four token columns; not `id`; no update or delete. The repository selects exactly those.
- **B5:** one GET. 401 without session, 403 for students and teachers (also when off), 404 for an admin when off, 422 for a bad filter.
- **B6:** the API reads prices, limits and retention from the same variables as the command; they must be set in both env files. With the dashboard on, an invalid price list stops the API at start; with it off, it is ignored.

### Response and screen

- Filters: `from` and `to` as UTC days, inclusive, 30 days by default, inside the retention (90 days up to today, none in the future); `model` as an exact name, offered from the data.
- Navigation (2026-12-11): with the interface setting on, the shell of an `admin` and its home link to `/admin/usage`; with it off the route does not exist and the home keeps saying there are no tools.
- Indicators: model calls, failures, retries (`attempts - 1` of counted calls), input and output tokens, estimated cost, average and maximum latency; and apart, the calls with no attempt count or no tokens, and the rows of the fake model, never priced.
- Charts per day: calls and failures; tokens; estimated cost; latency. Errors by outcome.
- Budget, independent of the filters: today's provider requests and the month's estimated cost against the configured limits, with the states: within, passed, not configured, cannot be checked.
- Charts are CSS bars inside the table of the same values (as the weekly activity table), without a library. Unknown is never drawn as zero.
- Indicators and daily series count the provider's calls; rows of the fake model are listed and counted apart.
- With metering off (`recording` false) no limit is `within`, and the screen says so. The shared function and the command are unchanged.
- The model filter is applied in memory over the rows of the retention; it never reaches SQL.
- A limit is `passed` when the known consumption exceeds it (a call without attempt count counts as one request). Otherwise it is `cannot be checked` when some consumption it covers is unknown: for the day, a call without attempt count; for the month, a call without a price, or without input or output tokens whose price is above zero. `within` only when the recorded calls suffice (calls that left no row cannot be seen) (owner, 2026-12-11, after the review of the pull request). The command keeps its lower-bound behaviour.
- "Calls" are model calls: a question with no material has no record.
- Budget status is structured by the shared function; the command's output and exit codes do not change.

## Risks / Trade-offs

| risk | control |
|---|---|
| Figures shown to a student or teacher | guard before anything else; negative tests per role; browser test |
| The application role can now read the records (reverses stage A) | listed columns, one query path, no record returned; privilege tests under the real role |
| Column privileges may not keep `xmin` hidden (TD-095) | check on a real server and record the result |
| A day with one call is that call: its tokens, latency, outcome and retries (TD-098, owner decision pending before activation) | day is the finest grain; no hour, no identifier; `admin` only; off by default |
| Model name from the filter reaches SQL or the page | never sent to SQL, length limit, rendered as text |
| Slow query on many rows | range limited to the retention, statement timeout; aggregate in SQL later if needed |
| Estimates read as a bill | label on every cost; unknown shown as unknown |
| Settings differ between API and command | documented; the response shows which limits are configured |

## Migration Plan

No schema change. `db-migrate` applies the new grant; `db-verify` clean; then the settings. Rollback: switch off, or revert and run `db-grants`.

## Open Questions

None.
