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

The minor of the first pass about old rows drawn for an instant is closed by the correction below.

## Finding of the automated review of the Pull Request (P2), corrected

The first fix rebuilt the editor whenever the stored revision changed, so the late answer of a save started in an earlier visit erased what was being typed (the minor the adversarial review had also noted). The editor now keeps the set it was built from until a save or a reload of the current visit.

| Check | Result |
| --- | --- |
| New test: the cache receives a newer set while a row is edited | failed before the correction (1 failed, 23 passed); passes, and the save is sent with the old revision |
| New test: reload whose cache notification is late | passes; it guards the reload against the order that broke the save |
| Vitest with coverage | 999 passed, 1 skipped; statements 96.83 % |
| Typecheck, lint, format, build | clean (`check:api-types` needs files outside the copied folder and is left to CI) |
| Playwright mocked suite; 150 repetitions of the topics test | 54 passed; 150 passed |
| Manual check repeated, with a save held until after leaving and returning | the typed text stayed; the next save got `409` and said so; reload showed the stored set; save, clear and page change kept the rows |

Third pass on the redesign, static and read-only: **PASS WITH GAPS**, no Blocker or Major. Its two minors on the report and the new test were corrected. One stays open: after the late answer of an earlier visit, the notes above the form can describe the newer set while the rows show the older one, until the next save is refused as stale.
