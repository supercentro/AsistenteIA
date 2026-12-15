# Verification of `student-practice-questions` (2026-12-14)

All runs in disposable Docker containers (host App Control blocks mypy and uvicorn). Fictitious data, fake model, no call to a provider. No persistent database was touched.

## Failing runs before the code

| Tests | Result |
|---|---|
| `tests/integration/test_student_practice_api.py` | 8 failed (routes absent) |
| `practiceSummary.test.ts`, `StudentPracticePage.test.tsx` | 14 failed, 3 passed (the three "no route" cases) |
| Three tests added for review findings 1 to 3 | 3 failed, 18 passed |

Deviations: the teacher-notice test, the role scenario, the E2E test and the coverage tests added for review finding 4 were written after the code they check.

## Gates on the final code

| Gate | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check` | clean (476 files) |
| `mypy --strict app tests` | no issues (437 files) |
| Unit | 2912 passed, 11 skipped, 2 xfailed |
| Integration | 1673 passed |
| Privilege gate (7 stages) | exit 0; role suites 550 passed; roles mode 686 passed |
| Vitest | 1030 passed, 1 skipped |
| Prettier, ESLint, `tsc`, build | clean |
| Playwright (mocked API) | 55 passed, 11 skipped (need a real backend) |
| `openspec validate --strict` | valid |

Database: the suites run against throwaway databases built by the migrations up to `0017`; no migration and no new grant; `db-verify` and the drift self-check run inside the privilege gate.

## Manual verification against a real backend

API started with the production command, fake model, both switches on: anonymous 401; teacher 403; student without consent 403 `CONSENT_REQUIRED`, and again after withdrawing; enrolled student 200 with 4 published questions and no draft; not enrolled, unknown document and malformed subject 404; `POST` 405. No 500 and no password, email or material text in the API log.

Browser (Playwright MCP, 320 px): four answers with no request, storage and cookies unchanged, summary 50 % with the topic "2 of 3 wrong" and two pages to review; a new visit reads again with no result.

This browser pass ran before the fixes of the review (focus on the last question, wording of the subject 404, notice of few answers). Those are covered by component tests and, for the focus, by the Playwright test in Chromium.

## Independent adversarial review

Separate subagent, read-only: PASS WITH GAPS, no blocker or major. Findings 1 to 5 (minor) fixed. Finding 6 accepted as design D9: the teacher notice follows the frontend switches.

## Open

- `docs/base-standards.md` section 8 and `openspec/config.yaml` record the owner's decision of 2026-12-14 (updated after the gates above, with the owner's approval; text only).
- TD-104 open: the quality of the questions is NO-GO.

## Addendum, 2026-12-14 (added after the archive)

- The automated Codex review requested on Pull Request #111 **failed without completing**. It is not a review and no conclusion is drawn from it; the only independent review of this change is the subagent review above.
- The manual browser pass ran before the fixes of that review, as already stated above; it was not repeated.
