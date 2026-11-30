# Group 10: final verification (2026-11-30)

Run after the last change to code and tests.

| Gate | Result |
|---|---|
| `vitest run --coverage` (copy, API address redirected) | 51 files, 811 passed, 1 skipped; 97.29 % statements, 92.1 % branches, 99.08 % functions, 97.72 % lines |
| `tsc -b`, ESLint, Prettier | clean |
| `check:api-types`, `vite build` | up to date, built |
| `playwright test` | 41 passed, 9 skipped |
| `openspec validate teacher-pedagogical-recommendations --strict` and `--all` | see the session output; both passed |
| Switches in committed files | `.env.example` `false`; only the Playwright dev server sets `true` |
| Backend, contract, data model, Docker, dependencies | no diff |

Not run: `npm ci` and `npm audit` (no dependency or lock file changed; CI runs both); the backend
jobs (no backend file changed; CI runs them); the nine real-backend browser specs.

**Final copy:** approved by the owner on 2026-11-30 (step 0 report). Every gate above except `npm ci`
and `npm audit` was run again after the last edit of documentation and of one test name, with the
same results (811 passed, 1 skipped; 41 browser tests, 9 skipped; OpenSpec 31 of 31).
