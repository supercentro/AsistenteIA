# Design

## Context

Facts of `main` (a689371):
- The job `privileges` already builds a disposable cluster with the real `db-bootstrap`, `db-migrate`, `db-verify` and four ephemeral role passwords; `check_results.py` fails on a failure, a skip or fewer tests than a minimum.
- `app.main:app_factory` refuses a superuser database role. `LLM_BACKEND=fake` and `EMBEDDER_BACKEND=fake` are accepted with `APP_ENV=test`.
- `FakeLLMService` repeats the question and never cites; `create_app` has no parameter to inject another model. The fake embedder is a hashed bag of words, so retrieval needs shared words.
- `real-backend.spec.ts` ends by exhausting the login rate limit; `playwright.config.ts` reuses any server that already answers on the base URL; Vite defaults to 5173.

## Goals / Non-Goals

Goal: one reproducible run proving that what the student sees as source comes from the file the teacher uploaded, through the real API, worker, roles and browser. Non-goals: answer quality, a real model, load, deployment.

## Decisions

### D-E1 (approved: option A) - the deterministic model of the E2E
- **Recommended:** a test-only entry point under `backend/tests/` that replaces the model builder with a stub and then calls the production `app_factory()` (so the restricted-role check still runs). The stub takes a sentence from the first block of the retrieved context and answers with it followed by `[1]`. The citation is derived from what was retrieved; the question contains no marker. This meets "answer with citation" of §9.2.
- Alternative: start `app_factory` unchanged with `FakeLLMService`. Sources are shown as "Material recuperado" without a citation. Simpler and the exact production entry point, but §9.2 is only partly met.
- Rejected: markers typed in the question (forbidden by the owner); changing `FakeLLMService` (product code).

### D-E2 - what proves that the source is the processed material
The spec writes a file with a random token in every sentence and a random file name. It asserts: the document reaches "Listo" with at least one fragment; the answer is not the no-material response; the listed source has that file name and its snippet contains the token; with D-E1 recommended, the answer contains the token and the label is "Material citado en la respuesta". A text typed by the test is never accepted as proof by itself: the token is not part of the question.

### D-E3 (approved) - the existing authentication spec
Recommended: run `real-backend.spec.ts` in the same step, **after** the main flow, with one worker, excluding the expiry case by title (excluded, not skipped). It covers the other half of TD-041 (CORS, 401, 429 under the restricted roles).

### D4 - where it runs
A new step `privilege_gate.sh browser-flow` in the job `privileges`, after `roles-mode` and before `summary`, on the already verified flow cluster. The summary gets two more reports (Playwright JUnit: main flow, at least 2; authentication, at least 5) with zero skips. No new job and no change of required checks. Both runs go through `npm run test:e2e`, as `base-standards.md` §9.2 words it; without `E2E_REAL_BACKEND=1` the same command skips them.

### D5 - processes and credentials
The step starts the API, the worker and Vite itself, waits for each to answer, always stops them, and keeps their logs in the runner temp directory. Each process gets only its own variables: the API `asistente_app` and an ephemeral `JWT_SECRET`, the worker `asistente_worker`, the teacher creation `asistente_cli`; none gets the administrator credentials. The processes also read `.env` files from their working directory, so the step refuses a checkout that has any. The teacher password is generated, masked and passed on standard input. Ports are not 5173 or 8000, and the step fails if its ports are already taken, so it can never test another server.

### D6 - local reproduction
The same runner works from a developer machine with disposable containers. It is not wired to `docker compose` and never touches the compose project or database of the owner. On this Windows host the Python processes run in containers (launchers are blocked).

### D7 - the spec file
`frontend/e2e/main-flow.real-backend.spec.ts`, gated by `E2E_REAL_BACKEND=1` like its siblings, so the job `frontend` keeps skipping it and `npm run test:e2e` stays backend-free by default. Accounts: the teacher from the environment; two students registered through the interface.

## Acceptance criteria

1. In the job `privileges` the main flow passes with 0 skips, with API and worker connected as their restricted roles.
2. The source assertions of D-E2 hold; no Gemini client is built and no API key exists in the job.
3. A student who is not enrolled does not see the subject and cannot ask about it.
4. The test is shown to fail when it should (temporary mutations): worker not started; the application role without the read of chunks; the stub citing without context.
5. Five consecutive green runs of the job before it is relied on.
6. The existing checks of the gate and their minimums are unchanged or stricter.

## Risks / Trade-offs

- A browser download or a flaky step in a **required** job can block every merge (seen once on 2026-12-10 in `frontend`) -> bounded waits in the step and the 40-minute limit of the job (the install steps have no timeout of their own), logs kept, no blind retries; if it proves unstable, stop and ask before weakening anything.
- The job grows from about 5 minutes by a few more (limit 40).
- The stub proves wiring, permissions and the interface, not that a real model grounds or cites (L66). The Gemini spec stays manual.
- A test-only entry point differs from production by one function; it lives under `tests/`, refuses to run outside `APP_ENV=test` and is not in the images' command.
- The fake embedder depends on shared words: the material and the question are chosen well above the 0.3 threshold.
- The rate limits of register and login constrain the order of the tests.

## Migration Plan

None: no data, schema or product change. Rollback is reverting the pull request.
