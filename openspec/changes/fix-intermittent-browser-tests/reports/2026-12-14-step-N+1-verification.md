# Verification

Disposable containers from `mcr.microsoft.com/playwright:v1.64.1-noble`, on a copy of `frontend/`. The automated runs use no backend, database or model; the manual check below does.

## Before the fix

| Check | Result |
| --- | --- |
| Full mocked suite, 25 cold runs, 2 CPUs | 1 run failed: `admin-mfa.mocked.spec.ts:57`, the stub answered 401 |
| Step change forced between typing and sending the code | the test fails |
| Topics keyboard test, 150 repetitions, 4 workers | 3 failed, `waiting for getByLabel('Hasta la página 1')`; the page showed "Temas guardados." and "Este documento no tiene temas" |
| `vitest run DocumentTopicsPage` with the new test, which delays the cache notification | 1 failed, 21 passed: `Unable to find a label with the text of: Título del tema 1` |

## After the fix

| Check | Result |
| --- | --- |
| Vitest with coverage | 997 passed, 1 skipped; statements 96.83 % |
| Typecheck, lint, format, build | clean |
| Step change forced | 1 passed |
| Topics keyboard test, 150 repetitions | 150 passed |
| Full mocked suite | 54 passed, 11 skipped (need a real backend) |

## Manual check in a browser

Disposable stack (own network, database and ports), real API and worker with the fake model, a fictitious subject and file, Chromium driven by the Playwright MCP. The API did not change, so there is no separate `curl` step; the browser used the real one.

- Removing every topic and saving, then adding one and another, then changing pages with the confirmation: the rows stayed after each save, the title came back trimmed and the focus went to the heading.
- A change made by another session: `409`, the typed text stayed with its explanation, and reloading showed the stored set.
- At 320 px there is no horizontal scroll. The only console messages were those of the provoked `409`.

The stack was removed afterwards. CI had not run when this was written.

## Adversarial review

Separate subagent with a clean context, read-only and static. First verdict **FAIL**: 1 Major, in the evaluation report and TD-104 (the criterion of usable questions had been applied without the "small edit" of its approved wording), and minor points: contradictory sentences in TD-089 and TD-105, a stale comment in the sign-in spec, missing detail of the failing run and an overstatement in the proposal. All corrected. The code and test change alone was **PASS WITH GAPS**.

Accepted by nobody, recorded as open minors:

- If the teacher saves on a slow network, leaves the page, returns and types before the answer arrives, the late answer rebuilds the form and the typed rows are lost without a message. Before the fix they stayed and could overwrite what had just been saved. Read from the code, not reproduced.
- After a save or reload the previous rows can still be drawn for an instant before the new ones.
