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
