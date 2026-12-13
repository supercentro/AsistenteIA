# Proposal: chat-fail-fast-and-previews

## Why

Two limits that every student can meet:
- With a persistent provider limit the client library makes up to 6 requests per question; the student waits about
  34 s for a 502 and six requests of the quota are spent (TD-096). `CHAT_LLM_TIMEOUT_SECONDS` bounds each attempt,
  not the wait.
- `GET /conversations` declares `last_message_preview` and always returns `null`, so conversations are told apart
  only by date (TD-059, TD-066).

## What Changes

- A question makes at most 2 requests to the provider (new setting `CHAT_LLM_MAX_ATTEMPTS`, 1 to 6, default 2).
- The configured timeout bounds the whole wait for the answer, retries included.
- `last_message_preview` is filled with the start of the conversation's first question.

No change to response codes, error bodies, schema, migrations, privileges or dependencies. The interface already
shows the preview when the API gives one.

Out of scope: follow-up retrieval (TD-091), a `Retry-After` on `LLM_UNAVAILABLE`, a different rule per status code,
renaming `last_message_preview`, an index on `messages` (TD-060).

## Capabilities

### New Capabilities

### Modified Capabilities
- `rag-chat`: bounded wait and number of requests when the provider fails.
- `conversation-history`: the list carries a preview of each conversation.

## Impact

`backend/app/services/llm_service.py`, `backend/app/core/config.py`, the conversation repository, service and
endpoint, `backend/.env.example`, `docs/api-spec.yml` (description only) and the generated frontend types,
`docs/development_guide.md`, `docs/technical-debt.md`. Both limits are tested without calls to the real provider.
