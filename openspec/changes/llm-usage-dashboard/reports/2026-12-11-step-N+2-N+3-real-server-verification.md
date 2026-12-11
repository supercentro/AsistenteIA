# llm-usage-dashboard — real server (curl) and browser verification (2026-12-11)

Disposable stack only: PostgreSQL 15 with data in memory (db-bootstrap, db-migrate to `0013`, db-verify: no findings), two Uvicorn processes with the production arguments connected as `asistente_app`, one Vite server; ports on loopback; fictitious accounts and eight fictitious usage rows; fake model. Removed afterwards. The owner's containers, volumes and databases were not used.

## curl

| Server | admin | teacher | student | anonymous | bad token |
|---|---|---|---|---|---|
| dashboard on | 200 | 403 | 403 | 401 | 401 |
| default (off, price list that is not JSON) | 404 | 403 | 403 | 401 | 401 |

- With the dashboard off the server starts although the price list is invalid.
- Invalid filter: admin 422 (404 when off), teacher 403, anonymous 401.
- 422: day before the retention, day in the future, years 0001 and 9999, `from` after `to`, empty model, model with NUL, newline or bidirectional override, 101 characters, `from=1e309`.
- 200 with no 500: a model name carrying SQL, a percent-encoded surrogate, an unknown parameter.
- POST and DELETE: 405.
- The answer holds no identifier, address or time of day. Totals and rows agree with `llm-usage-report` run on the same rows (calls, failures, requests, tokens, cost `0.0062`, thresholds: daily passed, monthly cannot be checked); unknown figures are `null`, never zero. The row older than the retention is not shown; the 60-day one is outside the 30-day default.
- Server log: no traceback, 500, password, token or address.

## Browser (Playwright MCP)

- Administrator: sign-in lands on `/admin`; the link `Consumo del modelo` opens `/admin/usage`; figures, budget and tables match the API; "Desconocido" where unknown.
- Filter by a model with no rows in the period: empty state, budget still shown. Widening the period to 90 days shows its row.
- Console: no warnings or errors.
- Teacher on `/admin/usage`: "Acceso no permitido", no link, and no request to `/admin/llm-usage`.

## Playwright Test

The committed suite with mocked responses (50 passed, 11 skipped that need a real backend) and the real-backend flows of the job `privileges` (main flow 2, authentication 5). The usage page has no committed end-to-end test against a real backend: its real-server evidence is this report and the integration tests.

## Budget states after the fix (same disposable stack, rebuilt)

Uvicorn with the production arguments, connected as `asistente_app`, metering and dashboard on, fictitious rows (today: one call without attempt count and one without tokens).

```text
high daily limit, priced models:
{'requests_today': 5, 'requests_today_uncounted': 1, 'daily_requests_limit': 100, 'daily_status': 'cannot_be_checked', 'month_cost_usd': 0.007, 'month_calls_without_cost': 2, 'monthly_status': 'cannot_be_checked'}
high daily limit, models priced 0:
{'requests_today': 5, 'requests_today_uncounted': 1, 'daily_requests_limit': 100, 'daily_status': 'cannot_be_checked', 'month_cost_usd': 0.0, 'month_calls_without_cost': 2, 'monthly_status': 'within'}
daily limit below the known requests:
{'requests_today': 5, 'requests_today_uncounted': 1, 'daily_requests_limit': 3, 'daily_status': 'passed', 'month_cost_usd': 0.007, 'month_calls_without_cost': 2, 'monthly_status': 'cannot_be_checked'}
```

The screen did not change; the browser walkthrough above still applies.
