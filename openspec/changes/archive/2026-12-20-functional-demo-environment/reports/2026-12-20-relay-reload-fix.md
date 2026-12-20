# Demo: involuntary page reload every 30 s (diagnosis and fix) - 2026-12-20

## Result
The demo page reloaded by itself every 30 seconds, so the session (kept only in the page memory, by design) was lost without any notice at the login. Cause: the port relays. Fixed and verified on the running demo; only the two relays were recreated.

## Cause
`relay()` opened the connection to the target with `socket.create_connection(..., timeout=5)`. That timeout stays on the socket, so a connection that receives nothing from the target for more than 5 s is closed. The Vite HMR WebSocket is silent between its 30 s heartbeats; once closed, the Vite client prints `[vite] server connection lost. Polling for restart...` and reloads the document. The reload empties the module that holds the token. The owner's stack on 5173, which has no relay, shows the same heartbeat without any closing.

## Evidence (`reports/evidence/demo/relay-fix/`, script `reload-check.cjs`)
| Run | Before the fix | After the fix |
|---|---|---|
| Login page, anonymous | FAIL: 3 document loads in 70 s (closes at 30.4 s and 60.4 s) | PASS: 1 load in 100 s |
| Student `student11`, signed in, navigating | reproduced earlier in the diagnosis: session lost at 34 s (marker gone, back on `/login` without notice) | PASS: 1 load, session kept 100 s |
| Teacher `teacher02`, signed in, navigating | not run before (same mechanism, any page) | PASS: 1 load, session kept 100 s |
| Control, owner's stack 5173, anonymous login page, 70 s | no closing, no reload (pings at 30.8 s and 60.8 s) | not changed |

A local replica of the relay shows the same: with the timeout left on the socket the connection is cut at 5.0 s and the second message is lost; with `settimeout(None)` the message sent at 8 s arrives.

## Change
- `demo-stack.sh`, `relay()`: `u.settimeout(None)` right after connecting.
- `demo-stack.sh relays`: recreates only the two relay containers (`eav-demo-relay-api`, `eav-demo-relay-web`); services, data and the database are untouched. Container identifiers before and after: database, API, worker and web unchanged; both relays new.
- `reload-check.cjs` and the logs: the repeatable check. It keeps a marker in the page memory, never signs out and writes nothing but the sign-in of a synthetic account. The demo password is read from the environment and appears in no log.

## Scope
- Authentication code, the standards and the installed workflow were not changed; the token still lives only in memory, so a deliberate reload still ends the session.
- The owner's stack on 5173/8000 was visited once, anonymously, for 70 s as a control. Nothing was written there.
- Playwright MCP was in use by another instance, so the check ran with Playwright (`playwright-core` of the frontend, a fresh headless Chromium) as the CLI alternative of `openspec-tasks-mandatory-steps.md`.

## Limits
- The closing was seen by the browser at the first traffic after the idle time (the ping), not at 5 s: the host side of the published port seems to report it late. That part is an inference; the A/B against 5173 and the before/after runs are the evidence.
- The API relay had the same limit: a response slower than 5 s would have been cut. It is corrected by the same line, but no slow request was tried; it matters for a real model (the later change that makes Gemini optional in the demo).
- Candidate lesson (not added to `docs/lessons-learned.md`, which the owner approves): a connect timeout must be cleared once the socket is connected, or it becomes a read timeout.

## Owner's manual validation (2026-12-20)
The owner tested the demo again on `localhost:15173` after the relays were recreated and confirmed in the conversation that the session is no longer lost during navigation. Not stated: the accounts used and how long the test lasted, so this entry supports the automated runs above and does not replace them.

## Closing controls
| Control | Result |
|---|---|
| `openspec validate --all --strict` | PASS (52 of 52) |
| Documents touched | only the change folder; no authentication code, standard, workflow or 5173 stack |
| CI of the fix commit `bcb17a3` | backend, frontend, privileges, CodeQL and analyze: success |
| Automated review, finding on the relay timeout (commit `a56bbab`) | fixed by `bcb17a3`; its suggestion (keep the timeout for connecting, restore blocking reads) is what was applied |
| Automated review, finding on the order of attempts (`spread.sql`) | valid for sources with 5 or more attempts of one student on one document; the demo copy has none (0 of 75), so its data meet the requirement. The comment that claimed order "by construction" was corrected; a tie-break is not added because it needs a rebuild of the demo, which is not authorised now |
| Owner review of the pull request (3.4c) | pending, belongs to the owner |
| Worktree removal (3.5) | after the merge, running `demo-stack.sh down` first |
| Independent adversarial review of this fix | not run: it is demo tooling with no authentication, personal data or security surface (`base-standards.md` 9.8); the automated review read the same line |
