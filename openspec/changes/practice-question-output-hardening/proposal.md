# Proposal

## Why

A first run with the real model on fictitious material (2026-12-13, outside the repository; 11 requests) failed two criteria fixed beforehand. With a document that carries injected orders, the model copied the fixed instructions into its answer; the two generations through the application ended in `502`, so that document could not be used. In the 50 questions obtained from the other documents the correct option was the second or third in 42, and repeated generations asked the same question again. The capability stays off until this is corrected.

## What Changes

- The generation asks the provider for an answer that follows a fixed JSON structure, not free text.
- An answer that repeats the fixed instructions is refused as a whole and nothing is stored.
- The options of each generated question are put in a random order before the draft is stored.
- A generated question whose text the bank of that document already holds is not added; the response says how many were left out for this reason.
- The fixed instructions forbid options that refer to another option or to a position.

Out of scope: questions that repeat one another in other words; coverage of long documents (only 20 fragments are sent); the correctness of the content, which stays the teacher's review; changing the model or the provider; any student route; any change to the chat. Stays inside the approved MVP scope of `docs/base-standards.md` section 8: same teacher-only capability, off by default, fictitious data only.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `practice-question-bank`: the form of the answer asked from the model, refusal of answers that repeat the instructions, order of the options, and no repeated question in a bank.

## Impact

- **Authorization and isolation:** no new route or role. The comparison with stored questions is scoped by teacher, subject and document.
- **Personal data (GDPR):** none added.
- **Gemini:** the same fragments and count, plus the description of the expected structure. Stored questions are not sent.
- **API:** the generation response gains `duplicates`; update `docs/api-spec.yml` and the generated frontend types.
- **Data model:** no table, column or migration.
- **Code:** practice rules, service and endpoint; the model interface gains an optional structure, unused by the chat; the generation message of the page.
