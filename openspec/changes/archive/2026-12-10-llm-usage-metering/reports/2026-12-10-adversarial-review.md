# Independent adversarial review (2026-12-10)

Separate subagent, clean context, static reading only.

## First pass: FAIL

One Major, about the artifacts and missing verification reports; no Blocker and no Major in code, privacy or privileges.

| severity | finding | outcome |
|---|---|---|
| Major | tasks, design and reports did not reflect the implementation | reconciled; reports added |
| Minor | usage rows are linkable by transaction order, not only by hour | stated in TD-095 |
| Minor | the monthly cost limit could be silently unchecked | the report now says so and exits 3 |
| Minor | `NaN`, `Infinity` and huge prices | refused |
| Minor | rows of the fake model were priced and counted | shown apart, never priced or counted |
| Minor | the 2 s timeout does not bound the wait for a connection | comment corrected; TD-094 |
| Minor | the hook also reaches the library's synchronous client | commented |
| Minor | `httpx2`, CLI commands in `data-model.md`, `.env.example` order | corrected |
| Minor | the chat with metering not run under the application role; no model-failure test over HTTP | module added to the roles mode; test added |
| Question | the daily threshold uses the current UTC day only | recorded in TD-094 |

## Second pass: PASS WITH GAPS (no open Blocker or Major)

Remaining Minors, then closed: the spec and the guide now describe the exit when a limit cannot be checked; the task and the design no longer claim that the gate minimums were raised; a test covers the attempts of a failed call; the design no longer says the added latency was measured. The full integration run predates the first-pass fixes (the focused integration and the full gate ran after them).
