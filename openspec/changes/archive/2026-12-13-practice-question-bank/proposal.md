# Proposal

## Why

Students can only ask questions; the product offers no way to practise the material. A bank of questions generated from a subject's documents and reviewed by its teacher is the base for practice quizzes, progress and study suggestions, and it can be built without processing any student data. The owner approved formative exercises with fictitious data on 2026-12-13.

## What Changes

- The owning teacher generates multiple-choice questions (four options, one correct, an explanation and the source fragments) from one of their `ready` documents, or from one topic of it.
- Generated questions are drafts. The teacher edits, publishes, unpublishes or deletes them. Editing a published question returns it to draft.
- Gemini stays the provider. Generation is one bounded call per request.
- Each metered model call records its purpose (`chat` or `practice`).
- Switched off by default (`PRACTICE_QUESTIONS_ENABLED`, `VITE_PRACTICE_QUESTIONS_ENABLED`), fictitious data only.
- Scope update (owner approval of 2026-12-13): `docs/base-standards.md` §8 and `openspec/config.yaml`.

Out of scope: any student view or endpoint, attempts, correction, grades or scores, progress, recommendations, question types other than single-choice, bulk or automatic generation, export, and the institutional assistant. Formative practice only: nothing here grades a person.

## Capabilities

### New Capabilities

- `practice-question-bank`: generation, review and lifecycle of practice questions of a subject by its owning teacher.

### Modified Capabilities

- `llm-usage-metering`: a recorded call states its purpose and the usage report separates calls by purpose.

## Impact

- **Approved MVP scope**: outside the original MVP; inside it only through the scope update listed above.
- **Authorization and isolation**: teacher routes only, each scoped by the owning teacher and the subject in the repository; students get no access.
- **Personal data**: none added. No student data is read. The new tables hold material-derived text.
- **External service**: fragments of a teacher's document are sent to Gemini (free tier, fictitious data only, TD-063). Topic and document titles are not sent.
- **Contracts**: `docs/api-spec.yml` (new teacher routes) and `docs/data-model.md` (two tables, one column) must change.
- **Code**: new model, repository, service and endpoint in `backend/app`; migration `0017` and privilege matrix; a teacher page in the frontend. No new dependency.
