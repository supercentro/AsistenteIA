# Spike: the installed provider client (planning evidence, 2026-12-10)

`langchain-google-genai` 4.5.0, `langchain-core` 1.8.1, `google-genai` 3.3.0, built as `main` builds it (no `max_retries`), pointed with `base_url` at a fake HTTP server inside a container **without network**, with an invented key. No Gemini request.

| fake server answers | result | HTTP requests per logical call | time | usage returned |
|---|---|---|---|---|
| 200 | success | 1 | 0.1 s | input 120, output 37 (reasoning 7 included), total 157 |
| 503, 503, 200 | success | 3 | 3.8 s | that of the final answer only |
| always 429 | `GoogleRateLimitError` | **6** | **33.7 s** | none |
| 400 | `GoogleInvalidRequestError` | 1 | 0.0 s | none |

An `httpx` request hook passed as `client_args={"event_hooks": {"request": [...]}}` counted exactly what the server saw (3 and 6). `aiohttp` is not installed; if it were, the library could use it and the hook would count nothing.

What this does not prove: the shape of the real provider's answers, its billing, or which failed attempts it charges.
