# Proposal

> Planned and implemented on 2026-12-10 with the owner's authorisation (D-E1 option A and D-E3 approved). Merged to `main` through pull request #73 (`a71916d`) after five consecutive green runs of the job on GitHub, and a sixth on `main`.

## Why

No automated test walks the main flow of the product: a teacher uploads material, the worker processes it, the teacher enrols a student, the student asks and gets an answer with its source. The browser suite in CI stubs the API; the real-backend specs are skipped in CI; the backend chat tests insert chunks with SQL instead of processing a file; no browser run uses the restricted PostgreSQL roles. `docs/base-standards.md` §9.2 and the course requirements demand a committed Playwright test of this flow before the final delivery (TD-041, TD-020).

## What Changes

- A committed Playwright spec of the whole flow, driven through the interface, with a denied case (a student who is not enrolled).
- A disposable runner of the stack for that spec: the API as `asistente_app`, the worker as `asistente_worker`, the teacher created through the CLI role, deterministic fake embedder and model, no Gemini.
- The job `privileges` runs it, with the existing real-backend authentication spec, and fails on any failure, skip or missing test. Existing required checks keep their names.
- The text of TD-041 and the development guide are brought up to date.

Not changed: product code under `backend/app` and `frontend/src`, API contract, database schema, grants, GitHub Settings. Out of scope: the spec that calls Gemini (stays manual), answer quality, the token-expiry case (needs a second server), deployment, the other real-backend specs of the teacher (their steps are part of the new flow).

## Capabilities

### New Capabilities
- `main-flow-e2e`: what the end-to-end test of the main flow proves and under which conditions it runs.

### Modified Capabilities
- `continuous-integration`: the privilege gate also runs the browser flow against the restricted roles.

## Impact

- Files expected: `frontend/e2e/main-flow.real-backend.spec.ts`; a test-only server entry point under `backend/tests/` (D-E1); the step `browser-flow` inside `.github/scripts/privilege_gate.sh`; `.github/workflows/ci.yml` (job `privileges` only); `backend/tests/unit/test_ci_workflow.py` and `test_e2e_app.py`; `docs/development_guide.md`, `docs/technical-debt.md`.
- Dependencies: no new package; Node and the pinned Playwright browser are added to the job `privileges`. Builds on `database-least-privilege` (gate and clusters), the fake embedder and the fake model settings accepted only with `APP_ENV=test`.
- Academic: closes the mandatory end-to-end test; does not close deployment evidence.
