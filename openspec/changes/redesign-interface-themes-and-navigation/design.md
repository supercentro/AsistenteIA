# Design

## Context

- Tailwind 4 with tokens in `frontend/src/index.css` (`@theme`); `tests/designTokens.test.ts` parses them, checks contrast and rejects palette classes in the listed files. Only the student flow is listed (TD-112).
- `components/AppShell.tsx` is a header with two links; the teacher reaches analysis screens through links on the subject page.
- Nothing is written to browser storage today; several tests assert that nothing sensitive is stored.
- `playwright.config.ts` defaults to `localhost:5173` and reuses a running server, which on this machine is the owner's stack.

## Goals / Non-Goals

**Goals:** one token set for two themes, one shell for three roles, no behaviour change beyond what the specs state.

**Non-Goals:** see "Out of scope" in `proposal.md`.

## Decisions

1. **Themes with `light-dark()`.** Each colour token is declared once as `light-dark(<light>, <dark>)`; `color-scheme: light dark` follows the system and `:root[data-theme]` forces one. Alternative: duplicated token blocks under a media query and a selector (two places to keep in step).
2. **Theme selector and storage.** A labelled native `select` with system, light and dark (keyboard and screen-reader support without new code). `localStorage` key `asistenteia.theme` holds only `light` or `dark`; selecting system removes the key and the `data-theme` attribute, so CSS follows the system by itself, also while the application is open. Read before the first render in `main.tsx`; storage errors are ignored (the choice then lasts until reload). Alternatives: storing `system` (a value that says nothing), a two-state switch (rejected by the owner), an inline script in `index.html` (only needed to avoid a flash when the choice differs from the system; deferred), a server setting (needs backend).
3. **Starting palette** (final values are those that pass the contrast test):

   | Token | Light | Dark |
   |---|---|---|
   | canvas / surface | `#f4f7f7` / `#ffffff` | `#0f1718` / `#172224` |
   | ink / ink-muted | `#0f1c1e` / `#465a5d` | `#e8f0f0` / `#a9bbbd` |
   | accent / on-accent | `#0f766e` / `#ffffff` | `#2dd4bf` / `#04302b` |

   `danger` gets its own `on-danger`, because a dark theme needs dark text on a light red.
4. **Shell.** Side column from 768 px, menu below. The collapsed state lives in memory only. Subject links are derived from the route (`/subjects/:subjectId/*`). Their heading is the subject name read from the query cache only, from `['subject', userId, subjectId]` or else from the `['subjects', userId]` list, observed so that it updates when the screen loads it, with fetching disabled; otherwise the generic "this subject". The not-available and not-allowed views tell the shell, through a small context, to drop the name. The cache is cleared when a session ends. Visibility reuses `lib/features.ts`; routes keep their guards, which stay the only client-side restriction (the backend is the authority). The links of the subject page stay, so the existing teacher specs keep holding.
5. **Icons** are a small set of inline SVG components, decorative (`aria-hidden`), with the text label as the name. No library.
6. **Source panel.** One `SourcesBlock` rendered either in the message or in the panel, chosen by a media-query hook at 1280 px, so sources are never duplicated in the DOM. The chosen answer is component state, reset when the conversation changes. Markers in the answer text stay plain text.
7. **Materials screen.** New lazy route under the teacher guard; it reuses `DocumentUploadForm` and `DocumentsSection` and their hooks. Back links of the topics and practice-question screens point to it. The drop area is progressive: the file input stays. The accepted types stay `.pdf,.txt,.md`; the API keeps deciding.
8. **Bars stay table-based** (`BarTable`, `ShareBar`), restyled. No chart library; the mockups' vertical charts are not reproduced where a table already carries the figures.
9. **One change, one branch, one pull request.** Phases are commit groups, reviewed with screenshots at each end; the verification steps run once at the end. Alternative: one pull request per phase; rejected by default because a dark theme over half-migrated screens would reach `main` broken. Approved by the owner on 2026-12-21.
10. **`frontend-design` skill** is installed outside the repository with model invocation disabled; only the owner invokes it. It is no step of this workflow, and the constraints here (system font, existing data, this palette) prevail over its advice.
11. **Deleting a conversation** uses a bin icon instead of the visible wording. The control keeps its accessible name, which identifies the conversation, a tooltip with the same text, and the confirmation before deleting. Approved by the owner on 2026-12-21.

## Risks / Trade-offs

- [A screen keeps a palette class and is unreadable in dark] → the token test covers every `.tsx` under `components` and `pages`, not a hand-kept list.
- [Tests that select by header structure break] → update them by role and name; no assertion about behaviour is weakened.
- [Playwright reaches the owner's 5173] → start a dev server on another port with the same flags and set `E2E_BASE_URL`; never run against 5173 or 8000.
- [Deadline of 2026-12-24] → phases are ordered by use; if time runs short the owner decides whether to ship fewer phases with the theme control held back.
- [A cached name shown for a subject the user lost access to] → the not-available views drop it; a test covers a name loaded before the loss.
- [Name missing on a deep link] → the generic label; a reload ends the session, so the list is normally loaded first.

## Migration Plan

Merge one pull request; the local stacks are updated only on the owner's separate authorisation. Rollback: revert the merge commit (no data or API change). A stored theme value is ignored by the previous version.
