## Why

Two mocked browser tests failed now and then (TD-089, TD-105), so a red CI run could not be trusted. Both were reproduced and their causes are different.

- **Topics of a document (an application defect).** After a save, the editor was rebuilt as soon as the call succeeded, sometimes before the saved set had reached the page. The teacher saw "Temas guardados." above an empty form, "Este documento no tiene temas". Saving that form again, after confirming the warning about changed pages, would have sent the empty set. 3 failures in 150 repetitions, with the message of the CI run.
- **Administrator sign-in with a code (a test defect).** The test computes the one-time code when it types it and the stub computes it again when it arrives. When the 30 s step changes between the two, the stub answers 401. 1 failure in 25 runs of the suite, and every time when the step change is forced.

## What Changes

- The editor is rebuilt when the stored revision changes, besides after a save and a reload.
- The stub accepts the code of the current or the previous step, still only once.
- A component test that delays the cache notification, so that the order that failed happens every time.

## Impact

`frontend/src/pages/DocumentTopicsPage.tsx`, its test and `frontend/e2e/admin-mfa.mocked.spec.ts`. No API, database or specification change (`skip_specs`): the page already had to show the saved set.
