# chat-fail-fast-and-previews: implementation report (2026-12-13)

Branch `feature/chat-fail-fast-and-previews`, from `main` at `1d5c04a`. No call to the real provider, no
real data. All databases and containers were disposable.

## Failing runs before the implementation

- `pytest tests/unit/test_llm_bounded_calls.py`: 7 failed, 1 passed (the pass is the existing recovery of one 503).
- `pytest tests/unit/test_conversation_preview.py`: collection error, `app.services.conversation_preview` missing.
- `pytest tests/integration/test_conversations_api.py` with the endpoint of `main`: 3 failed, 18 passed.

The two repository tests of `first_questions` were added after the review, over existing code. Mutations: without the
student filter 1 fails, without the role filter 3 fail. Also: without `max_retries` 2 bounded-call tests fail, without
the deadline 1 fails.

## Task 1.3: evaluation harness

It keeps one attempt per call, so the request ledger counts as before. The review found that the new deadline cancelled
the call before the client's own timeout and lost the error kind; the harness now uses a deadline 5 s above it.

## Unit tests changed (task 3.1)

`test_llm_usage_capture.py` (the client now receives `max_retries`), `test_chat_settings.py` and
`test_worker_settings.py` (new setting), `test_evaluation_llm.py` (harness deadline). No test expected a null preview.

## Gates on the final backend code

| Check | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check` | clean |
| `mypy --strict app tests` | no issues, 423 files |
| Unit | 2695 passed, 11 skipped, 2 xfailed |
| Integration (not role_bound, not realmodel) | 1566 passed |
| Privilege gate: flow, drift, unit, role suites, roles mode | pass; 156, 548 and 662 tests |

Linux `python:3.12-slim` containers with `uv sync --frozen --extra ingestion`. One intermediate integration run failed
entirely because its database container had not started; it was rerun complete.

## Manual verification (task 5.1)

Real `uvicorn` process under the restricted roles, fake provider on loopback, network without egress, invented key,
timeout 6 s:

| Case | Status | Provider requests | Time |
|---|---|---|---|
| Provider answers | 200 | 1 | 1.9 s |
| Persistent 429 | 502 `LLM_UNAVAILABLE` | 2 | 1.6 s |
| Silent provider | 502 `LLM_UNAVAILABLE` | 1 | 6.0 s |

The list returned `last_message_preview` with the first question; a teacher got 403; neither the question nor the key
appears in the API log.

## Adversarial review (task 8.1)

Independent subagent. First verdict FAIL: (M1) generated frontend types not updated; (M2) no test guarded the student
filter of the new query (no leak); minors on the harness, the role filter, blank previews, the debt status and a
missing setting in a test list. All addressed.

Second pass by the same reviewer on the fixed code: **PASS (adversarial)**, no blocker or major open, no new finding.
TD-103 accepted by the owner on 2026-12-13.

## Frontend and end to end (task 6.1), on the final code

Playwright image `v1.64.1-noble`, repeated after the last backend change: generated types, type check, lint, format,
973 unit tests (1 skipped) and build pass; mocked suite 53 passed (11 real-backend tests skipped there); browser flow
under the restricted roles 2 (main flow, which now checks the preview in the list) and 5 passed. The failure message of
the chat is covered by the mocked suite. The owner's stack and ports were not used.
