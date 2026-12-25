# TDD evidence (`docs/base-standards.md` §9.2)

Tests were written and run before the code. Backend commands ran in a container with the worktree mounted; frontend with `npx vitest run`.

| Group | Command (tests) | Failing run before the code | After |
|---|---|---|---|
| Data and manifest (1.1) | `pytest tests/unit/test_quality_data.py` | 7 failed: the files did not exist | 7 passed |
| Repository and service (2.1, 2.3) | `pytest tests/unit/test_rag_quality_repository.py tests/unit/test_rag_quality_service.py` | 2 collection errors: missing repository and `SameRunComparisonError` | passed after implementation |
| Screen (3.2 to 3.6) | `vitest run src/pages/AdminQuality.test.tsx` | suite failed to load, no test ran: `strings.quality` and the page did not exist | 15 passed |
| Review findings (backend) | the three unit files above | 4 failed: impossible date, `not_classified` derivation, classification, abstention listed as lost | passed |
| Review findings (frontend) | `vitest run src/pages/AdminQuality.test.tsx` | 3 failed: «Sin clasificar», «No se clasifica», consumption of every run | 18 passed |

## Deviations

- The API integration tests (2.5) were written before the router but their first run was not recorded on its own. The route classification test failed during implementation until the new `run_id` parameter was handled.
- No separate tests for `ragQualityService.ts` and `useRagQuality.ts` (task 3.1): the page tests exercise them through MSW.
- `formatDifference` got its test together with its code.
- The helper of the `not_classified` derivation test did not walk lists, so it failed against a correct manifest after the implementation; the helper was corrected. Its first failing run therefore proved nothing about the manifest.
- The E2E spec and the sweep screens were added after the screen. The sweep still found a real defect on its first run (20 px breadcrumb link).
