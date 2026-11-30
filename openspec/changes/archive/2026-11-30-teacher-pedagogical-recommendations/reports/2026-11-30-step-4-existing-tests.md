# Group 4: existing tests and CI (2026-11-30)

- `features.test.ts`: extended with the new switch; the earlier cases are unchanged.
- Tests of the subject page, routes, ranking, signals and dashboard: unchanged and passing. The new
  link renders only with the four public switches.
- `tests/copy.test.ts` covers the new page and components (no inline Spanish copy in JSX);
  `tests/setup.ts` fails any test that writes `localStorage` or a cookie.
- `.github/workflows/ci.yml`: the frontend job runs the same commands; no change needed. The
  Playwright configuration sets the new variable for the mocked suite.
- `docker-compose.yml` and the Dockerfiles do not list the teacher variables; not changed.
