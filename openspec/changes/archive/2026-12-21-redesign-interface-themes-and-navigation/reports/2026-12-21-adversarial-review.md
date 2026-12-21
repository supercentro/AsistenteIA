# Task 9.1: independent adversarial review (2026-12-21)

A separate subagent, read only, reviewed the uncommitted change (route guards, stored data, cached subject
name, accessibility in both themes, upload, source panel, weakened tests), then verified the fixes.

First verdict: **FAIL** (one major). Verdict after the fixes: **PASS**; no open blocker, major or minor.

| Finding | Severity | Fix | Verified by the reviewer |
|---|---|---|---|
| M1: a file dropped beside the area could be opened by the browser and end the session | Major | file drags are blocked on the window while the upload form is shown | events are prevented; the navigation itself could not be reproduced in headless Chromium |
| m1: the source panel said there were no sources while the messages loaded | Minor | nothing is claimed until the messages are known | browser |
| m2: resizing across 1280 px dropped the focus to the page | Minor | focus goes to the thread | browser |
| m3: choosing a destination in the narrow menu lost the focus | Minor | focus goes to the menu button | browser |
| m4: the collapsed column expanded on moving to the account | Minor | state held above both frames, in memory | browser |
| m5: the theme selector was clipped in the collapsed column | Minor | compact size | screenshot |
| m6: the layout check exempted any scrolling ancestor | Minor | only `.overflow-x-auto` regions are exempt | code reading; suite re-run by the implementer |
| m7: status region, highlight while pending, disclosures kept across conversations | Minor | fixed | code reading |

The failing tests for M1 and m1 to m4 were run before the fixes: 6 failed, 29 passed.

Question Q1 (icon-only control that deletes a conversation): **approved by the owner on 2026-12-21**,
keeping its accessible name, the identification of the conversation and the confirmation (design
decision 11; covered by the existing chat tests that find the control by that name and confirm).

Gates after the last change: typecheck, lint, format:check, check:api-types and build pass;
test:coverage 1404 passed, 1 skipped (lines 97.07 %, branches 90.41 %); test:e2e 158 passed, 16 skipped.
