# Independent adversarial review (2026-12-10)

Separate subagent, clean context, static reading only (it ran nothing).

## First pass: FAIL (3 Major, no product defect)

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | Major | "the subject is not listed" was checked before the list had loaded, so a leaking list would pass | fixed (waits for the loaded empty list); mutation now fails |
| 2 | Major | the archived local gate runner does not run the new step, so its summary now fails | documented in the development guide; the archived script is history and was not edited |
| 3 | Major | artifacts did not describe what was built | reconciled; step reports added |
| 4 | Minor | `.env` files are read despite `env -i` | the step refuses a checkout that has them |
| 5 | Minor | the local recipe skipped the disposability guard | `clusters` added to the recipe |
| 6 | Minor | credential test only matched strings loosely | per-process assertions and ordering |
| 7 | Minor | no forced stop of a process that ignores the signal | bounded wait, then `kill -9` |
| 8 | Minor | documentation texts | corrected |
| 9 | Question | §9.2 words the E2E as run by `npm run test:e2e` | the gate now runs it through that script |
| 10 | Question | five green runs of the job cannot be had without a push | task 3.7 stays open |

## Second pass: PASS WITH GAPS (no open Blocker or Major)

Open Minor findings, **not fixed** (code left as the runs verified it):

- The env-file guard does not name `frontend/.env.development` and `.env.development.local`, which Vite also reads; the guide's wildcard wording is broader than the five names checked. Only matters on a developer checkout; CI has none of these files.
- The credential test does not inspect the array of variables passed to the browser runs.
- No current script runs the whole gate locally (recorded as TD-093).
