# Report: student-learning-profile, Pull Request 2 (frontend)

Date: 2026-12-03. Branch `feature/student-learning-profile-ui`, from `origin/main` `8ac9a34` (Pull Request 1 merged). Fictitious data, fake model and embedder, no Gemini, no persistent database.

## Decisions applied
- Q11 (approved 2026-12-03): "Borrar todas mis preferencias" stays visible and works on the account page with the interface switch off; the panel to read or edit exists only with `VITE_STUDENT_PREFERENCES_ENABLED=true`. The spec delta `frontend-account-privacy` and `design.md` were updated first.
- Q7 and Q8 stay open. No contract, architecture, standard, infrastructure or backend change.

## What was built (frontend only)
- `lib/features.ts` `studentPreferencesEnabled()` (exact value `true`), `vite-env.d.ts`, `.env.example`.
- `services/preferenceService.ts`; hooks `usePreferences`, `useSavePreferences`, `useRemovePreferences`, `useDeleteAllPreferences` (the answer of a request sent by another session is ignored; keys include the user).
- `components/PreferencesPanel.tsx` in `ChatPage` (two native radio groups with "Sin preferencia", notice next to the save action and in its accessible description, states: loading, read error with retry, 404 as "not available" or "not enrolled", 500, 503 or no answer with "read again", 401, 403 `CONSENT_REQUIRED` through the existing interceptor, never the server text); `components/PreferencesSection.tsx` in `AccountPage` (students only, also held students).
- Spanish copy in `strings.es.ts`; draft policy lines shown on the policy page and consent screen only with the switch on.
- Test-only: `tests/preferences.ts`; `e2e/student-preferences.mocked.spec.ts`; `playwright.config.ts` env and `PUT` in the mocked CORS headers.

## TDD evidence (task 8.2)
Failing run before any implementation: `vitest run` of the five new or extended files: **5 files failed, 25 tests failed** (missing `preferenceService`, `PreferencesPanel`, `studentPreferencesEnabled`, `strings.preferences`). After the implementation and three test-side corrections (waiting for the load, serving `/users/me` on the account page, the retry of a failed read): the files pass (95 tests).

## Results (after the last code change)
| Check | Result |
|---|---|
| `prettier --check .`, `eslint .`, `tsc -b --noEmit`, `check:api-types`, `npm run build` | clean |
| Vitest with coverage, whole suite (after the review fixes) | 57 files, 930 passed, 1 skipped; thresholds met (all files 96.9 % statements). One earlier run showed two unrelated tests (`LoginPage`, `DocumentTopicsPage`) failing under load; both passed alone and in the next runs (the same intermittent timing seen once in the CI of `main` after PR #49) |
| Mutation checks (16, repeated after the review fixes): switch, role, late answer, notice description, 404 mapping, delete-all gated by the switch, delete-all for teachers, a failed save no longer resets the draft, policy lines always, unknown outcome, one null sent, stale value after removal, focus after removal, stale-read notice, synchronous guard of delete-all and of save | 16 of 16 detected |
| Playwright Test (own Vite server on 5613, API mocked; repeated after the review fixes) | 46 passed, 9 skipped (the real-backend specs need a stack); the new spec covers keyboard, 320 px without horizontal scrolling and an accessibility scan |
| Real run (Playwright MCP, disposable PostgreSQL, production Uvicorn arguments, application role, fake model; Vite on 5612, API on 8612) | consent, save (`PUT` 200 with CORS), row seen in the database, question body without the choices, nothing in local or session storage or cookies, no horizontal overflow at 320 px, removal of one subject, deletion of all (2 rows to 0); with both switches off: the account action present and one `DELETE /users/me/preferences`, no panel, no read or replace request; the API log holds no email, password, token or choice |

All ports and containers created for this were removed; the owner's 19 containers, ports 5173 and 8000 and the main folder were not touched (a screenshot written by the tool into the main folder by mistake was deleted at once; the folder keeps its 10 entries).

## Adjustments to the standards (authorised and made on 2026-12-03)
1. Done (review finding 1): `docs/frontend-standards.md` rule on public variables (line 76): add `VITE_STUDENT_PREFERENCES_ENABLED` to the list of allowed public variables, with the same wording as the other switches (hides the entry point, not a security control).
2. Done: `docs/roadmap.md` records the real state of Feature 5.

## Independent adversarial review (task 8.7)
Reviewer: a separate agent with a clean context, read-only. **First verdict: FAIL (two Majors)**; after the fixes below no Blocker or Major is open.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | Major (process) | the new public variable is not in the list of `docs/frontend-standards.md` (line 76: any other variable needs the owner's approval) | fixed: the owner approved it on 2026-12-03; added as the sixth variable, existing text kept |
| 2 | Major | the account `unknownOutcome` copy sent the student to read preferences per subject, impossible with the panel off (Q11) | fixed: "you can repeat the action; deleting again has no other effect" (the backend answers 204 when nothing is stored); test added |
| 3 | Minor | focus lost when the removal unmounts the focused button | fixed: focus moves to the panel heading; test and mutation added |
| 4 | Minor | a 404 on save always said "not enrolled" although it is also the answer when the backend switch is off | fixed: "not enrolled or the function is no longer available" |
| 5 | Minor | the delete-all confirmation did not say irreversible and backups | fixed (copy pending approval) |
| 6 | Minor | `findIndex` -1 would misplace the policy section | fixed with a fallback and an order assertion |
| 7 | Minor | the test "sends null" sent no null; no test saved both null | fixed: one-null and both-null tests (with the message of nothing stored) |
| 8 | Minor | late answers only tested for save; no double-submit tests | fixed: hook tests for removal and delete-all (other and same session), double-activation tests for save and delete-all |
| 9 | Minor | a failed background refresh kept stale values without saying it | fixed: an info notice; test and mutation added |
| 10 | Minor | the Playwright server now has the switch on for the whole suite, including the real-backend specs, and `reuseExistingServer` can reuse a server without it | accepted and recorded here: the real-backend specs only see the panel; run the suite with `E2E_BASE_URL` pointing at an own server |
| 11 | Question | with the interface switch off the account page names "preferences" without explaining them | fixed: a one-line description under the heading that does not depend on the panel; the owner still decides the wording |
| 12 | Question | wording of mutation 8 | fixed: reworded in the table above |

## Finding of the CI of the Pull Request (fixed)
The first CI run of PR 2 failed in `frontend` on one of my own tests (two requests after a double activation of the delete-all confirmation). It was a real defect, not a flaky test: the guard read `isPending` from the render, so two activations before the next render could send two requests. Fixed with a synchronous guard (`useRef`) in the account section and in the panel's save and remove; the tests now fire two clicks in one `act` (no render between them) and two new mutation checks (guard removed) are detected. Full results below were repeated after this fix.

## Open items
Copy and policy lines approved functionally by the owner on 2026-12-03 (the legal wording of the policy is still not reviewed); Q7, Q8; the policy version stays `2026-10-v1` (TD-087 (a)); real students stay blocked by R-D10, TD-003, TD-063 and TD-064.
