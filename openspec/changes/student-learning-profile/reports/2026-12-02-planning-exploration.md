# Planning exploration of `student-learning-profile`

> **Superseded in part** by `2026-12-02-owner-decisions-and-review-resolution.md` and the corrected artifacts: unenrolment now deletes the rows (Q5), the migration is always a precondition of the deploy, the checks below are those of the first version.

- Base: `origin/main` `3ce5055`. Branch `plan/student-learning-profile` (local worktree, nothing committed). Planning only: no code, migration, database, environment or Gemini call; no other OpenSpec change touched.
- Owner decisions used (request of 2026-12-02): only explicit explanation preferences chosen from closed options; optional, per student and subject, visible, editable, deletable; no inference of understanding, performance or difficulty and no AI-generated memory; the chat unchanged without preferences; the RAG unchanged.

## What was read to ground the plan (read-only)

| Area | Evidence |
|---|---|
| Roadmap | `docs/roadmap.md`: Feature 5 text, principles 1, 4, 5, 7, 8, cross-cutting requirements, R-D1, R-D7, R-D10 |
| Prompt and chat | `backend/app/services/prompt_builder.py` (`SYSTEM_PROMPT`, `build_prompt`), `backend/app/services/rag_service.py` (`prepare`, `generate`, `persist`, `RetrievedContext`, the `rollback()` before embedding) |
| Evaluation | `backend/tests/evaluation/attribution.py` and `docs/backend-standards.md` §10: the harness calls the production `build_prompt` and `select_cited`; a prompt change must compare reports before and after |
| Switches | `backend/app/api/deps.py` (`require_teacher_activity`: role, then 404), `frontend/src/lib/features.ts` |
| Erasure | the archived `personal-data-erasure` change, `tests/integration/test_user_references.py`, the main specs `account-erasure` and `privacy-consent` |
| Privileges | `backend/app/db_privileges.py` and the checks listed in `design.md` P8 |
| Frontend | `App.tsx` (the chat is `/subjects/:subjectId/chat`, `ChatPage`), the account page and its tests |
| Rules | `openspec/config.yaml` rules per artifact, `docs/openspec-tasks-mandatory-steps.md`, `docs/base-standards.md` §8 and §9 |

## Findings of the exploration that shape the plan

1. Personalisation is **not** in the approved scope of `docs/base-standards.md` §8: the owner must approve the extension (Q1); planning does not edit standards.
2. The answers baseline with the real model is blocked (no Gemini): a prompt change must say what it could not measure (principle 1). The plan adds identity and structure tests, an offline evaluation, and asks whether to run a free-tier comparison before any use (Q8).
3. With the switch off the code can avoid reading the new table, so, unlike `0010`, a database without `0011` keeps working (design P6).
4. The existing erasure test fails until a new reference to `users` is declared: the dependency on `personal-data-erasure` is enforced by tests, not by convention.
5. The read phase must read the preference before the existing `rollback()` and the generation phase must stay free of the database.
6. Unenrolment keeps rows (like conversations), so a "delete all" route that does not require enrolment is needed for the student's right to remove them.

## Checks run on the planning artifacts

| Check | Result |
|---|---|
| `openspec validate student-learning-profile --strict` | valid (a first run warned about a requirement over 500 characters; it was split) |
| `openspec validate --all --strict` | 34 of 34 |
| Simulated sync in a throwaway copy with `openspec archive student-learning-profile --yes` | +20 added, 1 modified, no conflict; `validate --all --strict` 35 of 35 afterwards; nothing written in the worktree |
| Names of the modified capabilities exist in the main specs | `rag-chat`, `account-erasure`, `frontend-account-privacy` |
| Requirement text lengths | all under 450 characters |

## Not done

No independent adversarial review of the planning (it is task 0.2); no owner answers to Q1 to Q10; no code, migration or database; no check of the effect of a preference on a real model.
