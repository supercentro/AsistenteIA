# Step 8: end-to-end verification

2026-12-15. Disposable containers, fictitious data.

## Deviation from the mandatory step

Playwright MCP was **not** used: it writes its logs into the owner's main folder, which this task must not modify. The same flow was driven with a Playwright library script in the Playwright container, against a real backend and the Vite development server (`base-standards.md` section 9.2 accepts Playwright without MCP as an alternative when MCP is unavailable; the owner should accept or reject this reading).

## Real backend

Chromium at 320 px, all passed, no console or page error:

1. The new policy version asks for consent and accepting it continues.
2. Answering sends nothing.
3. Saving on request stores and shows the grade of the server (1 of 2).
4. History lists two attempts; the accumulated figures use the latest answer (2 of 2).
5. Comparison: one question from wrong to right; no horizontal scroll; no serious or critical accessibility violation.
6. One attempt opens with its answers.
7. One attempt is deleted after confirming; then everything from the account page.
8. Browser storage holds no result.

## Committed suite

`npm run test:e2e` in the container, with mocked API: 56 passed, 11 skipped (the specs that need a real backend are skipped as in previous changes). It includes `e2e/practice-history.mocked.spec.ts`.
