# Design

## Context

`practice-question-bank` sends a prompt and reads free text, taking the first JSON array of objects. In the real run the model copied the instructions, whose format example is itself a valid array, so the reader took the example and lost the five real questions. The installed `langchain-google-genai` accepts `response_mime_type` and `response_schema` per call; how `gemini-3.1-flash-lite` behaves with them is **not verified**.

## Goals / Non-Goals

**Goals:** a readable answer despite text in the material; no copied instructions stored; position of the correct option independent of the model; no literal repeats.

**Non-Goals:** see the proposal. No claim that injection is solved: it stays mitigated by structure, validation and the teacher's review.

## Decisions

1. **Structure per call.** `LLMService.generate` gains an optional `response_schema`. The Gemini implementation passes it with the JSON media type to that call only; the fake ignores it; the chat passes nothing. The schema fixes the shape, not the limits: the server rules stay authoritative. Alternative: `with_structured_output`, rejected because it replaces the message object that metering observes.
2. **Refuse copied instructions.** A pure function compares the answer (without case, spaces or backticks, and with JSON escapes undone) with each instruction sentence of 40 characters or more, without its final mark. Any match refuses the whole answer with the existing `502 LLM_INVALID_OUTPUT`. Refusing everything is preferred to dropping items: an answer that obeyed an order in the material is not trusted in part. Material that quotes those sentences would be refused too.
3. **Shuffle at storage.** The service shuffles the options and remaps the index, with a random source that tests replace. The instructions additionally forbid "all of the above" and references to positions, which shuffling would break; the teacher remains the check.
4. **Literal duplicates only.** Compared inside the store transaction, after the per-document lock, so concurrent generations cannot both add the same text. The key is the question text without case, Spanish accents, extra spaces or the punctuation of the sentence only: opening `¿¡`, the final `?` or `.`, and `,;:` closing a word. Every other sign, quotes included, is kept (independent review, 2026-12-14): a false duplicate loses a question silently, while a missed one is seen by the teacher. Letter case is ignored as approved, so `1 Mb` and `1 MB` count as the same. No column is added (at most 100 questions per document). Duplicates are removed before the requested count and the 100 limit are applied.
5. **Stored questions are not sent to the model.** It would avoid rewordings better, but it widens what reaches the provider, including text the teacher wrote. It needs its own owner decision.
6. **Response.** `duplicates` (integer) is added next to `discarded`; the page adds it to the message of the generation only when it is above zero.

## Risks / Trade-offs

- The provider may reject the structure or answer worse with it: only a real run shows it, with its own authorisation. Without it the capability stays off.
- Rewordings of the same question remain (seen in the run). This change removes only literal repeats.
- A refused answer still costs a request, and a document with injected text may keep failing.
- A compromised answer that paraphrases the instructions is not detected.
