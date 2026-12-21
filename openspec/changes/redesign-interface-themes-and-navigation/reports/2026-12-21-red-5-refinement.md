# Red run: group 10 (visual refinement), 2026-12-21

Command (frontend/): `npx vitest run src/pages/refinement.test.tsx src/tests/designTokens.test.ts`, with `ColumnChart` as an empty stub.

```
⎯⎯⎯⎯⎯⎯ Failed Tests 13 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/refinement.test.tsx > page header > shows the way to a screen of a subject and names it from what is loaded
TestingLibraryElementError: Found multiple elements with the role "navigation"
 FAIL  src/pages/refinement.test.tsx > page header > uses the generic label when the name is not loaded
TestingLibraryElementError: Found multiple elements with the role "navigation"
 FAIL  src/pages/refinement.test.tsx > activity > draws the weeks as columns with the same values as the table
 FAIL  src/pages/refinement.test.tsx > column chart > is decorative, writes each value and leaves an unknown one without a column
Error: expect(received).toHaveAttribute()
 FAIL  src/pages/refinement.test.tsx > chat messages > shows the time the server gave and none for a message it has not returned
 FAIL  src/pages/refinement.test.tsx > chat messages > shows the cited snippet of the side panel without opening anything
 FAIL  src/pages/refinement.test.tsx > materials list > shows short actions that still name their document, and a Spanish file control
Error: expect(element).toHaveTextContent()
 FAIL  src/tests/designTokens.test.ts > design tokens > light theme > ink on head reaches 4.5:1
 FAIL  src/tests/designTokens.test.ts > design tokens > light theme > ink-muted on head reaches 4.5:1
 FAIL  src/tests/designTokens.test.ts > design tokens > dark theme > ink on head reaches 4.5:1
 FAIL  src/tests/designTokens.test.ts > design tokens > dark theme > ink-muted on head reaches 4.5:1
Error: missing token --color-head
 FAIL  src/tests/designTokens.test.ts > design tokens > light theme > chart-alt on surface reaches 3:1
 FAIL  src/tests/designTokens.test.ts > design tokens > dark theme > chart-alt on surface reaches 3:1
Error: missing token --color-chart-alt
 Test Files  2 failed (2)
      Tests  13 failed | 241 passed (254)
```
