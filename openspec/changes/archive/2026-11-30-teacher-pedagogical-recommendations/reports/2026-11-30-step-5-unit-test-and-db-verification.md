# Group 5: unit tests and database state (2026-11-30)

- `vitest run --coverage` (copy with the API address redirected): 51 files, 785 passed, 1 skipped.
  All files: 97.26 % statements, 92.14 % branches, 99.06 % functions, 97.7 % lines. One unit case
  was added afterwards; the final gates of group 10 include it.
- `tsc -b --noEmit`, ESLint, `prettier --check`: clean. `check:api-types`: up to date.
- `git status` of `backend/`, `docs/api-spec.yml`, `docs/data-model.md`, `docker/`,
  `docker-compose.yml`, `package.json`, `package-lock.json`, `src/services/` and the signals and
  activity pages: empty.
- Database: only the disposable one of groups 6 and 7 (PostgreSQL on `tmpfs`). Row counts before
  and after the reads were identical (below, step 6). It was removed afterwards. No persistent
  database was written.
