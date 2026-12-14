# Verification (2026-12-14)

Disposable containers only; test model; no real model call; no persistent database touched. Base: `main` at `40eebe0`.

## Failing first

| Group | Before the implementation |
|---|---|
| Rules and API (tasks 1.1, 2.1, 2.3) | 70 failed, 125 passed |
| UI text (task 2.4) | 1 failed, 22 passed |
| Review findings M1, m1, m2 | 36 failed, 151 passed |

One of the 70 was a defect of the test itself (the teacher-edit guard generated twice); corrected, it guards behaviour that already held.

**Deviation:** the tests of review findings n1 and n2 were added after their fix (the script that added them failed and was not noticed). Compensated by mutation: without the fix for n1, 3 fail; for n2, 11 fail.

## Mutation checks (each rule removed or weakened makes tests fail)

Old labels, always normalise, never defuse, search the raw text only, no referring-option rule, no link rule, no NFKC for links, substring instead of whole option, without the new instruction sentence, no reason log: all detected. After the review fixes, repeated for the two tag readings, sign stripping, labels, both rules and the old link boundary: all detected.

## Replay of both real runs (A7), no model call

First run: 0 of 50 stored questions rejected. Second run: 10 of 55, all D5.

## Manual checks (test model, restricted database role)

Generate 5, repeat (0 stored, 5 duplicates), 10 (5 and 5), second document 10; all drafts; 4 metered calls; no question text in the log; the teacher's edit with a link and a referring option returns 200.
Browser (Playwright MCP): the new message is shown, no overflow at 320 px, no clickable link, no console warning.
The refusals themselves cannot be produced by hand with the test model; they are covered by the API tests.

## Independent adversarial review

Separate subagent, read-only. First pass **FAIL**: M1 (a combining mark let a literal context tag through, which the previous code prevented); m1 (links glued to `_` or letters passed); m2 (referring options wrapped in signs passed); m3 (undocumented false rejections); m4 (documentation pending). Fixed M1, m1, m2; m3 recorded in the design. Second pass **PASS WITH GAPS**: n1 (a mark followed by a letter) and n2 (operators stripped from options), both fixed; n3 (other list prefixes) recorded. Final pass **PASS WITH GAPS**, no open blocker or major. After it, one change not reviewed: the tag pattern was rewritten to remove quadratic backtracking with the same matches (tests pass; worst case 0.01 s).

## Final gates (after the last code change)

| Gate | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check`, `mypy --strict app tests` | clean |
| Unit | 2912 passed, 11 skipped, 2 xfailed |
| Integration | 1658 passed |
| Privilege gate (disposable clusters) | 156, 549 and 680 passed; flow and drift self-check passed |
| Frontend (unchanged since): typecheck, lint, format, build | clean |
| Vitest | 996 passed, 1 skipped |
| Playwright mocked | 54 passed, 11 skipped |

Database state: every database was a disposable container, removed afterwards.
