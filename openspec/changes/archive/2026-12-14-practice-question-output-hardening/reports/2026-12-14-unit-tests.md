# Verification report: `practice-question-output-hardening` (2026-12-14)

All runs in disposable Docker containers (the host blocks `mypy` and `uvicorn`), fake model, fictitious data. No real model call, no persistent database read or written.

## Failing runs before the implementation

| Tests | Result |
|---|---|
| `test_practice_rules.py` | collection error: `question_key` cannot be imported |
| `test_llm_service.py` | 2 failed (structure not passed) |
| `test_practice_questions_api.py` | 9 failed (the first run errored at setup because `_shuffler` did not exist; repeated with `raising=False`) |
| `test_practice_questions_guards.py` | 1 failed (waiting writer repeats a question) |
| `PracticeQuestionsPage.test.tsx` | 1 failed (no duplicates message) |
| Review findings (`test_practice_rules.py`) | 14 failed before the fix of the key and of the instruction check |

The three quoted-code pairs added after the second review have no separate failing run; they fail by construction with the removed quote rule, which the reviewer reproduced.

One concurrency test written first nested a request inside the event loop and raised `RuntimeError`; it was replaced by the lock-holding test in the guards file.

## Final gates

| Gate | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check`, `mypy --strict app tests` | clean |
| Unit tests | 2783 passed, 11 skipped, 23 deselected, 2 xfailed |
| Integration tests (`not role_bound and not realmodel`) | 1655 passed, 549 deselected |
| Privilege gate (privilege unit / role-bound / roles mode), `flow`, `drift-selfcheck` | 156 / 549 / 680 passed; `flow` and `drift-selfcheck` passed |
| Browser flow against a real backend, restricted roles | 2 + 5 passed |
| Frontend `typecheck`, `lint`, `format:check`, `build`, `check:api-types` | clean |
| Vitest | 996 passed, 1 skipped (pre-existing) |
| Playwright Test (mocked) | 54 passed, 11 skipped (need a real backend) |
| `openspec validate --strict` | valid |

Tests changed because behaviour changed on purpose: the order test now gives each generation different questions; `test_no_more_than_requested_are_kept` was removed (the requested count is applied when storing, covered by `test_duplicates_do_not_use_up_the_requested_count`); model doubles of the evaluation tools and tests accept `response_schema`.

Mutation check: replacing `order.index(item.correct_option)` by `order[item.correct_option]` fails `test_a_shuffled_draft_keeps_the_correct_text_and_an_edit_keeps_the_order`.

Database state: every suite creates and cleans its own disposable databases.

## Manual run with `curl`

Real Uvicorn with production arguments, role `asistente_app`, disposable cluster, fake model. It ran before the last change of `question_key` (quotes), which the questions used here do not touch.

| Call | Result |
|---|---|
| Generate 5 on an empty bank | `201`, 5 stored, correct positions 0, 0, 1, 3, 0; the marked option is the right text |
| Same again | `201`, 0 stored, 5 duplicates |
| Generate 10 | `201`, 5 stored, 5 duplicates |
| Another document, 10 | `201`, 10 stored, 0 duplicates |
| Database | 20 drafts; positions 0:7, 1:7, 2:1, 3:5; 4 metered calls with purpose `practice` |
| Log | 4 generation lines, no question text |

The refusal of copied instructions is not reachable with the fake model; the integration test covers it.

## Page check (Playwright MCP)

Sign in as a disposable teacher, open the questions of a document, generate twice: first "5 drafts", then "0 drafts" and "5 not added because the bank already held them". 5 drafts shown, no horizontal scroll at 320 px, no console warning or error.

## Independent adversarial review

Separate subagent, read-only. First pass: **FAIL** (2 Major: the duplicate key joined different code and formula questions; the shuffle test could not detect a wrong remap; plus minor points on undetected copies, a stale mock). After the fixes: **PASS WITH GAPS**, no Blocker or Major. Its remaining minor on quotes was fixed (rule removed); the comma and final-period cases and the prefix-match refusal are recorded in TD-104.

Last pass, on the removal of the quote rule: **PASS**, no Blocker or Major. With the old rule put back in a copy, exactly the three quoted-code pairs fail. It also searched the diff for secrets and personal data and found none; it did not re-run the gates.

## Still open

- The behaviour of the real model with the requested structure is **not verified**; a new authorised run is needed before use.
- The owner's grading of the 50 questions of the 2026-12-13 run.
- TD-104 (updated) and TD-105 (intermittent browser tests, new) remain open; no other debt was closed.
