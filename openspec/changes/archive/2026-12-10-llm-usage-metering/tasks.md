# Tasks

> Implemented 2026-12-10: M1 to M5, M7, M8 approved by the owner; M6 resolved from those criteria; table and grants approved for code and disposable environments. No Gemini, no real data, no persistent database migrated. Published afterwards through Pull Request #75 (`2672b95`), each step authorised by the owner.

## 0. Branch and decisions

- [x] 0.1 Step 0: work on `feature/llm-usage-metering` from `main`; merge only through a pull request
- [x] 0.2 The owner decides D-M1 to D-M8, approves the table and the scope; update the artifacts; `openspec validate llm-usage-metering --strict`

## 1. Database (tests first)

- [x] 1.1 Failing tests: migration up and down, constraints, privilege matrix and inventory (application inserts only; CLI reads and deletes; worker nothing), denied operations under the real roles
- [x] 1.2 Model, migration `0012`, `db_privileges.py`; `alembic check` clean; the minimum counts of the gate were left as they are (400 and 480; the runs gave 466 and 546), none lowered

## 2. Capture (tests first)

- [x] 2.1 Failing tests against a fake provider server: tokens of a success, attempts of retried and failed calls, each outcome, no tokens on errors, the hook is really used by the installed client, nothing of the request is kept
- [x] 2.2 Capture in `llm_service.py` without changing the protocol's behaviour, retries or errors
- [x] 2.3 Failing tests of the chat: one record per call, none without material, record when the turn is refused afterwards, failure to record changes nothing, off by default, no content in logs
- [x] 2.4 Repository (insert only) and the write after generation; settings and `.env.example`

## 3. Report and retention (tests first)

- [x] 3.1 Failing tests of `llm-usage report` and `purge` under the CLI role: totals, unmeasured calls, unknown price, thresholds and exit code, retention boundary
- [x] 3.2 Implement the two commands

## 4. Verification (mandatory steps)

- [x] 4.1 Step N: review and update affected unit tests (settings, privilege inventory, CLI)
- [x] 4.2 Step N+1: unit and integration suites, database state before and after, report in `reports/`
- [x] 4.3 Step N+2: real server with metering on and off, the table read with the CLI role. DEVIATION: driven by the committed browser flow instead of curl (`reports/2026-12-10-step-N+2-and-N+3-real-server.md`)
- [x] 4.4 Step N+3: no interface change; the committed end-to-end suite (job `privileges`) stays green with metering off, and once with it on
- [x] 4.5 Step N+4: `docs/data-model.md`, `docs/development_guide.md`, `docs/technical-debt.md` (undercount, time correlation, the 429 wait); confirm `docs/api-spec.yml` unchanged
- [x] 4.6 Mutation checks: record content or an identifier; fail closed; grant the application a read; each fails a test
- [x] 4.7 Independent adversarial review (`adversarial-review`: privacy, privileges, fail-open); no open Blocker or Major
- [x] 4.8 Final MUST gates after the last change

## Workflow follow-up

- Archive with `/opsx:archive` after the review; the new spec is synced then.
