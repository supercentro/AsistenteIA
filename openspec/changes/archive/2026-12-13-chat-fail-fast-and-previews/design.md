# Design: chat-fail-fast-and-previews

## Context

`build_llm_service` passes `timeout` to `ChatGoogleGenerativeAI` and leaves `max_retries` at its default of 6
(`langchain-google-genai` 4.5.0; `1` means no retry). `GeminiLLMService` receives the timeout and does not use it.
`list_by_student` returns conversations without their messages.

## Decisions

1. **Two attempts.** One retry keeps resilience against an isolated 503 (real runs of 2026-11-23 saw 503 and 504);
   a persistent 429 then costs 2 requests and a few seconds. A setting allows 1 (no retry) to 6 (today's value).
2. **Total deadline in the service.** `asyncio.wait_for` around the call with the existing timeout, so the worst case
   is that timeout and not attempts times timeout. It raises `TimeoutError`, already mapped to `LLM_UNAVAILABLE`.
   A slow first attempt can leave little time for the second: accepted. The evaluation
   harness uses a deadline 5 s above its client timeout, so its report still names the client's error.
3. **First question as preview.** A later question is often a follow-up ("and why?") that does not identify the
   conversation, and a label that changes with each turn is harder to find. The field name says "last message";
   renaming it would break the contract, so the contract describes what it holds.
4. **Plain text, one line.** Whitespace runs become one space, control and format characters are removed (the two
   joiners U+200C and U+200D are kept), at most 80 code points, with an ellipsis when cut (a cut can split a composed
   character). `null` when there is no question or nothing would be drawn.
5. **One query for the previews** of the listed conversations (first user message of each, ordered by `created_at`
   then `id`), with the same student scope as the list, in the repository.

## Risks / Trade-offs

- Fewer retries: more `LLM_UNAVAILABLE` on a flaky provider. The student can ask again; the setting restores it.
- Cancelling at the deadline does not stop the provider from counting a request already sent.
- No index on `messages.conversation_id` (TD-060): one scan per list. Acceptable at the current volume.
- The preview puts the student's own text in one more response; it is never logged and no other role reads it.

## Migration Plan

No data change. Rollback: revert; `CHAT_LLM_MAX_ATTEMPTS=6` restores the previous number of attempts alone.
