# Verification report — practice-question-bank (2026-12-13)

Branch `feature/practice-question-bank` from `origin/main` (`d7c40b8`). Nothing committed. Fake model only: no Gemini call, no real data, no persistent database.

## Environment

Disposable Docker containers on their own network (Python 3.12, `pgvector/pgvector:0.8.7-pg15`, Playwright 1.64.1 image); the worktree was mounted read-only. The host's application control blocks `mypy` and `uvicorn`.

## Test-driven evidence

| Group | Failing run before the implementation |
|---|---|
| Rules (parser, selection, prompt) | `pytest tests/unit/test_practice_rules.py`: collection error, `No module named 'app.services.practice_rules'` |
| Page | `vitest run src/pages/PracticeQuestionsPage`: file failed, `strings.practice` undefined |
| Topics of the list | `pytest ... -k offers_the_topics`: `KeyError: 'topics'` |
| Review findings | brackets around the array, order of the drafts and stale open form each failed before the fix |

**Deviation:** the first failing run of the API and migration tests (`test_practice_questions_api.py`, `test_migrations_practice.py`) was not recorded, although they were written first; the guard tests added after the review cover guards that already existed. Compensated with mutation checks: each of 18 guards was removed in turn and a test failed every time (owner of the document, owner of a locked question, drafts only, stale revision, edit returns to draft, cap re-checked when storing, rate limit, switch, context delimiters, grounding, topic page range, metering purpose, topic of another document, advisory lock, row lock, document deleted while storing, Save disabled during a write, bank read again after a failed generation).

On 2026-12-13 the owner accepted this compensating evidence, and the risks of TD-104, for opening the Pull Request only; TD-104 stays open.

## Results after the last code change

| Gate | Result |
|---|---|
| `ruff check`, `ruff format --check`, `mypy --strict app tests` | clean (433 source files) |
| Unit tests | 2747 passed, 11 skipped, 2 xfailed |
| Integration tests (`not role_bound and not realmodel`) | 1646 passed |
| Privilege gate: privilege unit / role-bound / roles mode | 156 / 549 / 680 passed; `flow` (with `alembic check`) and `drift-selfcheck` passed |
| Browser flow against a real backend, restricted roles | 2 + 5 passed |
| Frontend `typecheck`, `lint`, `format:check`, `build`, `check:api-types` | clean |
| Vitest | 993 passed, 1 skipped (pre-existing) |
| Playwright (mocked) | 54 passed, 11 skipped (need a real backend) |

One earlier Playwright run had one failure in `admin-mfa.mocked.spec.ts` (not touched by this change); the next full run and three repetitions passed. Intermittent, cause not investigated.

Database state: the integration suites create and clean their own test databases; no persistent database was read or written.

## Manual run with `curl`

Run before the last change (the default of `updated_at`), as was the browser check below; the automated gates above ran after it.

Real Uvicorn (`app.main:app_factory --factory --no-proxy-headers`), role `asistente_app`, disposable cluster, fake model.

| Case | Result |
|---|---|
| No session / student / other teacher | 401 / 403 / 404 |
| Owner lists, then generates 3 | 200 (0 items) / 201, all `draft` |
| `count` 11 / unknown topic | 422 / 404 |
| Other teacher / student publishes | 404 / 403 |
| Publish, repeated with the old revision | 200 / 409 `stale` |
| Edit a published question | 200, back to `draft` |
| Edit with NUL / lone surrogate | 422 / 422 |
| Publish, unpublish, delete | 200 / 200 / 204 |
| Malformed question id | 404 |
| Sixth generation request within a minute | 429 |
| Capability switched off, owner | 404 |
| Document deleted | 204; questions and sources 0 |

Metered calls had purpose `practice`. The API log had no question text, fragment text, e-mail or token, and no error. State before: users 4, subjects 1, documents 1 (left by the browser flow), questions 0, sources 0, usage 0; after removing the data of the run: the same.

## Browser check (Playwright MCP)

Real stack as above: sign in, open the subject, follow the link of the document, generate 5 drafts, publish one. Drafts and states, the notice, the correct option in words and the sources control were shown as specified; the console had no error or warning.

## Independent adversarial review

Separate subagent, static and read-only. First verdict **FAIL**: 1 blocker (no role-bound scenario for the new routes and stale head assertions, so the privilege job would have failed) and 1 major (guards without a test). Both fixed, with the minor findings, except line breaks and the neutralisation of formulas, recorded in TD-104. Second verdict: **PASS WITH GAPS**, no blocker or major open. Its three minor points (placeholders in this report, `updated_at` earlier than `created_at` on a new row, two frontend fixes without a test) were closed afterwards: a failing test and the same clock for both columns, and two component tests checked by mutation. A third review of those last changes gave **PASS**, with no open code finding

## Not verified

- Quality and correctness of questions from the real model.
- Migration `0017` on any persistent database.
- GitHub CI (nothing pushed).

## Finding on the Pull Request

The automated review of PR #101 (Codex, on `9d91316`) found that drafts already read from the server were appended again when the generation answered, showing them twice. Valid. A page test failed first (1 failed, 20 passed); the merge now skips known ids and the scenario is in the spec. Then: Vitest 994 passed, 1 skipped; typecheck, lint, format, API types and build clean; Playwright 54 passed, 11 skipped. Frontend only: the backend results above still apply. The separate subagent reviewed this fix incrementally: **PASS**, two minor points (the new test did not assert that the draft was already listed before the answer; this sentence), both closed. With the assertion the test still fails without the fix. On 2026-12-13 the owner accepted the compensating TDD evidence and the risks of TD-104 for the merge as well, as an exception; TD-104 stays open.
