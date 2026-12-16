# Proposal

## Why

The interface has no design system: colour classes are spread across components, navigation is underlined links inside cards, `Button` has only two variants and the chat page stacks a notice, a link and a preferences panel before the conversation. Jira story KAN-1 (high priority, due 2026-12-19) asks for a more professional and minimalist interface for students and teachers. The findings come from reading the code, not from the running application.

## What Changes

- **Base (phase 1):** colour, typography, spacing and radius tokens in `frontend/src/index.css` (`@theme`); shared button, field, card, alert, page header and loading, empty and error components built on them. Light theme, neutral base, one accent colour, system font.
- **Structure (phase 2):** header, navigation with a visible current item, content width and heading hierarchy in `AppShell`.
- **Student screens (phase 3):** login, registration, consent, privacy (layout only), subjects and chat. In the chat the conversation is the centre: compact notice, preferences collapsed until opened, discreet sources, and on narrow screens the conversation list behind a toggle.
- Visual and structural only. No route, permission, request, text of a legal notice or feature flag changes.

### Out of scope

- Teacher and account views (KAN-4): they only inherit the new base components and tokens. The exception is the teacher's subject list with its create form, which shares the page of the student's list and is restyled with it.
- Student practice screens (practise, history, overview, evolution and the recommendations panel of open PR #126): owner decision of 2026-12-16; they inherit the base components only and have no redesign story yet.
- Backend, endpoints, database, new features, dark mode, changes to legal texts, and new dependencies (icons, fonts, component libraries).

The change stays inside the approved MVP scope: it restyles existing screens.

## Capabilities

### New Capabilities

- `frontend-design-system`: visual tokens, shared base components and the rules every redesigned screen follows (one primary action, contrast, focus, touch targets, widths).

### Modified Capabilities

- `frontend-student-chat`: adds that the conversation is the centre of the chat page and that the conversation list can be collapsed on narrow screens.
- `frontend-explanation-preferences`: adds that the panel is collapsed until the student opens it.

## Impact

- **Code:** `frontend/src/index.css`, `components/`, the in-scope `pages/`, `lib/strings.es.ts` (only new control labels), tests and mocked browser specs.
- **Documentation:** `docs/frontend-standards.md` (tokens and components). `docs/api-spec.yml` and `docs/data-model.md` do not change.
- **Authorization and isolation:** no change. Route guards, the consent gate and the backend checks stay as they are.
- **Personal data (GDPR):** no new data is read, stored or sent. The consent and privacy screens change layout only; their text and `PRIVACY_POLICY_VERSION` do not change.
- **External services (Gemini):** none. The notice that names Gemini stays visible on the chat page.
- **Dependencies:** none added.
