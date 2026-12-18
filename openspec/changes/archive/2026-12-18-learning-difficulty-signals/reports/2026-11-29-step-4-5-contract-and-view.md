# Groups 4 and 5 - Contract and view

- Date: 2026-11-29.

## Contract (4.1)

Failing run before the contract: `test_api_contract.py`, 3 failed (`KeyError:
'LearningSignalsResponse'`), 24 passed. After adding the operation to `docs/api-spec.yml`: 27 passed.
`npm run generate:api` and `check:api-types` clean. Both `.env.example` files hold the new settings
as `false`.

## View (5.2, 5.3)

Failing run before the view: `TeacherSignalsPage.test.tsx`, 19 failed (no strings, route or page).
After: 23 passed; whole suite on a copy with the API address redirected to an unused port: 49 files,
735 passed, 1 skipped, 97.1 % statements. `lint`, `format:check`, `typecheck`, `check:api-types` and
`build` exit 0. Dashboard and ranking files are unchanged; the subject page gained one link.

The error state with retry is the screen's. The Spanish copy is a **draft** in `strings.es.ts`
pending the owner's approval (task 5.1, open).

# Group 6 - Review of existing tests (6.1)

- `test_worker_settings.py`: closed list of API settings; the new one added.
- `test_environment_files.py`: new test, both examples and the code default are off (lesson L26).
- `test_db_privileges_inventory.py`: failed on a `set.add` it cannot tell from `session.add`; the
  service now uses `|=`, as the ranking does. The test is unchanged.
- `test_db_roles_api_routes.py`: scenario for the new route under the application role. Its entry in
  `SCENARIOS` was first forgotten and the privilege gate failed on it; added.
- `playwright.config.ts`: the new public switch is on only for the test server.
- No other test reads the files touched. `docker-compose.yml`, Dockerfiles and workflows unchanged.
