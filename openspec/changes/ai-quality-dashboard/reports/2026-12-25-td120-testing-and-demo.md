# TD-120, testing deviations and demo (tasks 2.8, 2.9, 3.8, 5.2, 9.3, 9.4, 2026-12-25)

## Owner decisions (2026-12-25)

- The indicator of agreement with AI labels, with the note on abstentions, is approved.
- TD-120 is to be resolved within KAN-7; testing deviations reviewed; local demo for visual approval; no commit, push, merge or archive before it.

## TD-120

- (6) fixed: comparable runs form a `series`, histories are split by it, compared means show `scored`/`total` and warn when the cases differ, ambiguous dates show part of the identifier.
- (1) and (2) hardened with tests; (3), (4) and (5) stay: they need new evaluations (model calls) or a change of the approved design. The entry is `open`.
- The artifacts were revised first; no per-file confirmation was asked, on the owner's explicit instruction to resolve the entry.

## TDD and mutation checks

| Tests | Failing run | After |
|---|---|---|
| Series and coverage, service (`test_rag_quality_service.py`) | 12 failed, 32 passed | 44 passed |
| Series, coverage and identifiers, page (`AdminQuality.test.tsx`) | 5 failed | passed |
| Review finding 2 and 3 | 2 failed, 97 passed | 118 passed with the repository tests |
| Review finding 6 | 1 failed, 23 passed | 24 passed |

Written after their code, so checked by mutation (each made a test fail):

- `ragQualityService.ts`: no `encodeURIComponent`; a query parameter dropped.
- `useRagQuality.ts`: retry on; cache kept; same-run request enabled; user left out of the key.
- API guards (deviation of task 2.5): role dependency replaced by any signed-in user (12 failed); switch ignored; identifier pattern open; the dependency removed from each of the three operations; abstention scores not withheld.
- Guards of the manifest and of the producer fields: a value nothing derives, a declared noise, a second baseline, a producer field only in the service. The first version of the baseline guard did not fail (it read the entries by file name); it was fixed and failed.

## Gates after the last code change

| Gate | Result |
|---|---|
| `ruff check`, `ruff format --check`, `mypy --strict` (525 files) | clean |
| Backend unit | 3346 passed, 11 skipped, 1 xfailed |
| Backend integration | 1908 passed |
| `role-suites` / `roles-mode` | 565 / 725 passed |
| `alembic check` | no drift |
| Vitest with coverage | 1473 passed, 1 skipped, 97% of lines |
| ESLint, Prettier, `tsc`, API types, build | clean |
| Mocked Playwright suite | 171 passed, 16 skipped |
| `openspec validate --strict` | valid |

**Database baseline (deviation of task 5.1):** row count and digest of the 20 tables of the demo database were taken after its migration and administrator account, and compared after every backend suite: identical. The suites use their own `_test` databases and clusters.

**Not run:** `realmodel` tests (this change touches no embedding path) and the CI `browser-flow` job (it needs Python and Node together with a server process; it runs on the pull request). The deviations of tasks 2.5 and 5.1 of the first round stay recorded; this round compensates them and does not erase them.

## Second independent review (clean context, read only)

**PASS WITH GAPS**: no blocker or major; six minors and one question, handled before the gates above:

1. A DeepEval case that becomes an abstention is not listed: kept (design decision 5), now stated as a scenario.
2. `1` and `1.0` were comparable but in different series: one canonical form for both.
3. `oneOf` over integer and number in `api-spec.yml`: `anyOf`.
4. The guard did not check each value: table of derived values, no noise, one baseline per engine; guide, design and TD-120 say what it does not prove.
5. Producer-field parity was one-way: both directions.
6. A baseline newer than the other run was put as «comparada»: the baseline is always the base.
7. TD-120 status: `open` until the owner accepts it.

The fixes to these findings were not reviewed again.

## Demo (task 9.4)

Own containers `quality-db` and `quality-api` (port 38100, image built from the final code, fake model backend) and Vite from the worktree on 35173; one synthetic administrator. Playwright over it: four tabs in both themes and 360 px, no horizontal overflow, no console error, requests only to the two demo ports, two reads of `/admin/rag-quality`, 0 subjects and 0 `llm_usage_events`. `screenshots/` were taken again from it. `screenshots-synthetic/` show series and coverage with invented runs, marked on the image; the demo holds only the two archived runs, so «Comparativas» is empty there.
