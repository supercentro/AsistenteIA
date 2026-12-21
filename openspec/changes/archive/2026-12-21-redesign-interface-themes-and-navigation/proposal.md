# Proposal

## Why

The interface mixes two looks: the student flow uses design tokens (change `ui-minimalist-redesign`) while the teacher and practice screens keep the old palette (TD-112, story KAN-4), and there is no dark theme. Jira story KAN-2 (approved on 2026-12-21) asks for one consistent interface for every role, with light and dark themes and side navigation.

## What Changes

- Grey and turquoise palette replaces the indigo accent; light and dark themes with a three-option selector (system, light, dark); system is the default, and an explicit light or dark choice is remembered in the browser (only that value is stored).
- The header navigation becomes a collapsible side navigation with role-based links; subject-scoped links appear inside a subject, under its name when the application already has it (no new request). On narrow screens it is a menu.
- Every screen (student, teacher, administrator, authentication, account, consent, privacy, error pages) moves to the shared tokens and base components. This absorbs KAN-4 and the practice screens of TD-112.
- The chat shows the sources of an answer in a side panel on wide screens.
- The teacher's material gets its own screen, `/subjects/:subjectId/documents`, with a drag-and-drop area besides the file control. The subject page keeps the description, the links and the enrolments.
- The mockups attached to KAN-2 are the primary visual reference, adapted to the existing data and functions.

Second iteration (approved by the owner on 2026-12-21 after validating the first one on screen; same change and pull request):

- Every screen is recomposed to be compact and balanced and to use the available width, with no fixed limit to the page width.
- A page header with the way there (breadcrumb), compact indicator cards with icons that adapt to the width, column charts for the weekly questions and the daily calls, materials as a table, and a refined chat, navigation, forms and tables.
- Chat messages show a generic author icon and, when the server gave it, their time.

Delivered in four phases inside this one change: foundation, student, teacher, the rest.

### Out of scope

Backend, API, database, permissions, switches and privacy texts; new figures, filters or cross-views (no period selector or totals in activity, no extra usage filters); conversation titles; combining activity, topics, signals and suggestions in one screen; chart, icon, font or component libraries; anything of the reference product beyond its layout (no RAG telemetry, URL or folder upload, other file types or code).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `frontend-design-system`: every screen is covered, two themes, the remembered theme choice.
- `frontend-app-shell`: collapsible side navigation and its destinations per role.
- `frontend-student-chat`: source panel on wide screens.
- `frontend-teacher-materials`: material moves to its own screen with a drop area.

## Impact

- Code: `frontend/` only (tokens, shell, pages, components, tests).
- `docs/api-spec.yml` and `docs/data-model.md`: unchanged. No new endpoint, request field or dependency.
- Authorization and isolation: unchanged; the one new browser route is restricted to teachers and uses the existing document requests, which the backend authorises.
- Personal data and Gemini: no change. The only new browser storage is the theme choice (`light` or `dark`), which is not personal data.
- Documentation: the visual standard (`docs/frontend-standards.md` section 4.1) and the TD-112 entry, updated at the end according to what was actually validated.
- Stays inside the approved MVP scope (presentation only).
