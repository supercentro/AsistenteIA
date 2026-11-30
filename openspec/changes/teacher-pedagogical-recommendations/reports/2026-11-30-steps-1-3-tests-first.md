# Groups 1 to 3: tests first, implementation, mutations (2026-11-30)

Vitest ran on a copy of `frontend/` with `localhost:8000` replaced by an unused port, so no test
could reach a running stack. Baseline before any change: 49 files, 735 passed, 1 skipped.

## Failing run, before the code

`vitest run src/lib/recommendations.test.ts src/lib/features.test.ts src/pages/TeacherRecommendationsPage.test.tsx`

```text
❯ src/pages/TeacherRecommendationsPage.test.tsx (0 test)
 ❯ src/lib/recommendations.test.ts (0 test)
 ❯ src/lib/features.test.ts (16 tests | 8 failed) 18ms
Error: Failed to resolve import "./recommendations" from "src/lib/recommendations.test.ts". Does the file exist?
Error: Failed to resolve import "./TeacherRecommendationsPage" from "src/pages/TeacherRecommendationsPage.test.tsx". Does the file exist?
 ❯ src/lib/features.test.ts:39:12
 ❯ src/lib/features.test.ts:45:12
 ❯ src/lib/features.test.ts:50:12
 Test Files  3 failed (3)
      Tests  8 failed | 8 passed (16)
```

## After the implementation

The same three files: 56 passed.

## Mutations (on the copy; each removed or changed one guarantee)

First round: 11 of 14 detected. Survivors: sharing the cache key with the signals view, keeping the
cache after leaving, composing while one read was in flight. The component tests did not cover
them; three tests were added, **after** the code. Second round:

```text
detected  order by figure: Tests  1 failed | 57 passed (58)
detected  case of file name: Tests  1 failed | 57 passed (58)
detected  window end ignored: Tests  1 failed | 57 passed (58)
detected  topic count ignored: Tests  1 failed | 57 passed (58)
detected  sections mixed: Tests  8 failed | 50 passed (58)
detected  partial view on 404: Tests  1 failed | 57 passed (58)
detected  forbidden: Tests  1 failed | 57 passed (58)
detected  retry one only: Tests  4 failed | 54 passed (58)
detected  shared cache key: Tests  1 failed | 57 passed (58)
detected  cache kept: Tests  1 failed | 57 passed (58)
detected  compose while reading: Tests  1 failed | 57 passed (58)
detected  no absence note: Tests  3 failed | 55 passed (58)
detected  no counted note: Tests  3 failed | 55 passed (58)
detected  switch alone: Tests  4 failed | 54 passed (58)
14 of 14 detected
```

## Deviations from test first

- The three tests above were written after the code; the mutations are their check.
- The unit case of an empty or hostile title (task 1.1) was also added after the code. It is a
  pass-through of the pure function and has no mutation of its own; the component test of the
  hostile title was in the failing run's file.
- The Playwright specification was written after the view.

## Implementation notes

- `lib/recommendations.ts`: pure composition, no threshold, ratio or score.
- `hooks/useRecommendationSources.ts`: own query keys (design D1b), once per visit, not kept.
- `components/LeftOutDocuments.tsx` repeats the two blocks the ranking and signals views write
  inline; those views were not touched (task 3.2). Unlike them, it has no link to define topics:
  the specification of this view does not ask for one.
