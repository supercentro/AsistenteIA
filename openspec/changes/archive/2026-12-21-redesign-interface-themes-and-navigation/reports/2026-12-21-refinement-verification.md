# Group 10 verification: second visual iteration (2026-12-21)

Frontend only. No file under `backend/`, `docker/` or `docs/api-spec.yml` changed, and no request changed, so
no curl run was repeated.

## Gates, re-run after the last code change

| Gate | Result |
|---|---|
| `typecheck`, `lint`, `format:check`, `check:api-types`, `build` | pass |
| `test:coverage` | 1425 passed, 1 skipped; lines 97.01 % |
| `test:e2e` (dev server on 5273) | 159 passed, 16 skipped (real-backend specs, gated) |
| `openspec validate --all --strict` | 54 passed |

Widths checked in the browser suite: 320, 360, 768, 1280, 1920 and 2560 px, both themes; from 1920 px a
signed-in screen with navigation must use the viewport width minus the side column.

## Real backend

The selector of `main-flow.real-backend` for leaving the materials screen follows the breadcrumb, so the real
specs were re-run on a disposable stack (ports 18200/15373, synthetic accounts, CI's `tests.e2e_app` model),
removed afterwards: 12 passed, 3 failed, 1 skipped. `main-flow` passes; the three failures are the ones already
documented in `2026-12-21-step-7-curl-and-real-backend.md` (`evidence/real-backend/runs.txt`).

## Defects found during this verification and fixed

| Found by | Defect | Fix |
|---|---|---|
| browser suite | 612 px of horizontal scroll at 320 px in the conversation delete confirmation | the confirmation may shrink |
| browser suite | a scrolling region without keyboard access behind the usage column chart | the clipped table no longer scrolls |
| screenshots | at 1920x1080 a long source panel pushed the question box below the screen | the thread column keeps its own height |
| screenshots | the budget took two thirds of the width when there is no chart | it takes the row |
| independent review | with 30 or 90 periods the column values and dates overlapped and could overflow | each period keeps a minimum width and the chart scrolls inside its panel, latest first |
| independent review | the accessible name of the file control did not contain "Elegir archivo" | the name is the label and the button text |
| independent review | the question editor was named "Practicar" in its breadcrumb | "Preguntas de práctica" |

Specs adapted to the new design: `screens.ts`, `student-chat.mocked` and `ui-redesign.mocked` no longer open
"Ver fragmento" at 1280 px (a cited fragment is already open in the panel).

## Comparison with the KAN-2 mockups

Screenshots of the synthetic demo (web on 15273) are in `evidence/after-refinement/` (1920 light and dark, 360
light). The demo only has calls of the simulated model, so its usage screen draws no chart; the chart is in
`mocked-admin-usage-1536-light.png` (mocked data).

| Difference | Reason |
|---|---|
| Activity has no "Preguntas" total, period selector, topics table or suggestions | design decision 17; the owner keeps activity, topics and suggestions on separate screens |
| Usage has no state or type filter and shows eight cards, two more than the mockup (cost, maximum latency) | only existing filters and figures; all of them stay |
| Weekly columns have no numbered vertical axis; each column carries its value | design decision 8 |
| Chat: the collapsed preferences sit above the sources, not below | keeps them reachable when the sources are long, without remounting the panel on a resize; the focus order residual is below (TD-117) |
| Chat: with long sources the page scrolls; the mockup shows one short source | cited fragments are open in the panel; the question box stays in view at 1920x1080 |
| Conversations are titled by their first question, with a delete control and a "+" button only | existing data and actions |
| Navigation entries and wording differ from the mockups | the existing screens, permissions and formal Spanish copy |

Not checked: every state of every screen on the demo (for example an editor in edit mode); no validation with
teachers or students.

## Residuals of the independent review

- From 1280 px the preferences control is first in the page order and drawn at the top of the right column, so
  the focus goes right and then left. Moving it in the document would remount it on a resize.
- When the server returns a message that was shown optimistically, its time is added inside the message log.
  Whether a screen reader announces that time alone was not checked with a real screen reader.

Both are recorded as TD-117. Re-verification by the same independent reviewer: PASS WITH GAPS, no blocker or major;
its two remaining documentation gaps are closed here and in `docs/technical-debt.md`.

## Owner's visual approval (task 10.9)

On 2026-12-21 the owner approved the second iteration after validating the three roles by hand on the synthetic
demo (`localhost:15273`), and accepted the materials list laid out as a table, provided it keeps its
accessibility and functions (list semantics, order, actions and their names; covered by the unit and browser
suites and the accessibility scan). TD-117 stays documented. Authorised: commit and push to PR #155 and wait for
CI. Not authorised: merge, archive.
