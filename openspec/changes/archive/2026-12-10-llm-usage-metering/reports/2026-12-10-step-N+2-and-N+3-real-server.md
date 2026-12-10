# Step N+2 and N+3: real server and browser (2026-12-10)

Step N+2 asks for curl calls against the endpoint. DEVIATION: the calls were made by the committed browser flow instead, against a real Uvicorn process under the restricted roles, which exercises the same endpoint with authentication and consent; no endpoint or contract changed.

- Metering **off** (the default): the step `browser-flow` of the gate, 2 and 5 tests pass.
- Metering **on** (switched on only in the copy of the gate used by that run): 2 and 5 tests pass. Then, with the command-line role:

```
day model backend calls failures requests latency_avg/max_ms tokens_in/out unmeasured estimated_usd
2026-12-10 gemini-3.1-flash-lite fake 1 0 0+1_uncounted 0/0 0/0 1 unknown
llm-usage-purge: deleted 0 usage records older than 90 days
```

One record for the one answered question; the substitute model reports no tokens and no attempts, shown as uncounted and unknown.

Not proved here: figures of the real provider (no Gemini request was made; attempts and tokens are tested against a local fake provider with the installed client), and the latency the extra insert adds under load.
