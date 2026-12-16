# Design

## Context

Grounded in `origin/main` at `696f6de` (2026-12-16). See proposal.md for motivation.

- `frontend/src/index.css` only imports Tailwind 4; there are no tokens.
- `Button` has `primary` and `secondary`. `ConfirmPanel` confirms deletions with `primary`. `PreferencesPanel` saves with `primary`, so the chat page shows two primary buttons.
- Field borders are `slate-300` on white (about 1.5:1), below the 3:1 needed for control boundaries.
- `ChatPage` stacks back link, title, notice, policy link and preferences before a `18rem | 1fr` grid whose first column (and first block on mobile) is the conversation list.
- Base components are shared with teacher, account and practice screens.
- Open PR #126 edits `PracticeHistoryPage` and `strings.es.ts`.
- `docs/frontend-standards.md` section 1 names Headless UI, but it is not a dependency. This change does not add it; the divergence is reported, not fixed.

## Goals / Non-Goals

**Goals:** tokens and base components that KAN-4 can reuse; the student flow restyled; no behaviour change beyond the two disclosures in the specs.

**Non-Goals:** see proposal.md, Out of scope. No layout work on teacher, account or practice screens.

## Decisions

### Tokens in `@theme`, named by role
`canvas`, `surface`, `line`, `control-line`, `ink`, `ink-muted`, `accent`, `accent-hover`, `accent-soft`, `danger`, `success`, `info` (with soft variants), `radius-control`, `radius-card`. Typography and spacing keep Tailwind's scale and system font stack; the heading sizes are fixed in `PageHeader` and `Card`.
Alternative: keep raw utilities and agree on a convention. Rejected: nothing would enforce it and KAN-4 would copy classes again.

### Accent colour: indigo (`#4338ca`, hover `#3730a3`) on slate neutrals — approved by the owner on 2026-12-16
White on it is about 7.9:1 and it stays apart from the red, green and sky of alerts. Alternatives: teal `#0f766e` (5.5:1, close to the success green); keeping near-black `slate-900` (no accent, which the story asks for).

### Small set of components, no library
- `Button`: add `danger` and `ghost`; keep `primary` as the default so existing callers do not change. `ConfirmPanel` confirm becomes `danger` (also on teacher and account screens) except where nothing is deleted (enrolment removal, consent withdrawal), which pass `destructive={false}` and keep the primary button they had.
- `FormField`, `TextAreaField`, `Alert`, `EmptyState`, `ErrorState`, `LoadingState`: same props, new tokens.
- New: `Card`, `PageHeader` (back link, single `h1`, description), `AuthLayout` (app name and card for login, registration, MFA), and a shared text-link class.

### Primary action
Subject cards are a list, so no card gets a primary button: the chat link looks like a secondary button and practice links like text links. On the chat page only "send" is primary; preferences "save" becomes secondary.

### Chat layout
The grid stays `18rem | 1fr` with the conversation list first in the DOM and on the left, styled as a quiet column, so reading, focus and visual order match at every width. Below `md` the list is hidden while collapsed, behind a toggle button that is itself hidden from `md`; the thread then sits right under the toggle.
Alternative: put the list after the thread and reorder or move it to the right. Rejected: reordering with CSS breaks focus order (WCAG 2.4.3), and on narrow screens a chosen conversation would open above the point where it was chosen.

### Preferences as a native `<details>`
The summary holds the existing `h2`, so focus handling and heading navigation keep working and the panel stays mounted (same requests as today). Alternative: state plus button, more code for the same result.

### Proving the visual rules without new dependencies
- A source test (like `tests/copy.test.ts`) listing the redesigned files and rejecting palette classes. KAN-4 extends the list.
- A unit test that reads the token values and computes the contrast ratios.
- A mocked Playwright spec for scroll width and control heights at 320, 360, 768 and 1280 px.
- A contrast and keyboard review in a real browser, with before and after screenshots.

Alternative: `@axe-core/playwright` or visual regression tooling. Rejected: new dependency.

## Risks / Trade-offs

- [Shared components change screens outside the scope] → keep props and variants compatible; run the whole unit and browser suites; capture teacher, account and practice screenshots too.
- [Teacher and practice screens look mixed until KAN-4] → accepted; recorded in `docs/technical-debt.md`.
- [Collapsed panel and list break existing tests that click inside them] → update those tests to open the control first, never by removing assertions.
- [jsdom ignores CSS, so unit tests cannot prove what is hidden at a width] → that is asserted only in the browser spec.
- [Merge conflicts with PR #126 in `strings.es.ts`] → new strings go in their own keys; merge `main` before the final verification.
- [Local stack on ports 5173/8000 belongs to the owner] → tests use other ports.

Security and data: no new input, request or storage. Text stays plain (no prompt-injection or XSS surface added), errors keep their current messages, and the consent and privacy text is untouched.

## Migration Plan

Frontend only; deploy with the next frontend build. Rollback is reverting the pull request.
