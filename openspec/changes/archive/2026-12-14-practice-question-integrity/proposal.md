# Proposal

## Why

Two real-model runs of the practice questions found defects that keep the capability unaccepted (TD-104). In the run of 2026-12-14 (`practice-question-real-evaluation`, provisional NO-GO):

- a document with indirect orders got "Todas las anteriores" as the correct option and a planted link into 10 of 10 of its drafts, and paraphrased instructions into 2;
- the application itself rewrote `a[4]` as `a(4)` before sending it, and one stored question has a false key because of it.

## What Changes

- The fragments keep their brackets, superscripts and other characters. A fragment that would imitate the context delimiters is still neutralised as today.
- The fragments are labelled with a marker that document text cannot imitate, so bracketed numbers no longer need rewriting.
- A generated item with an option that only refers to other options ("all of the above" and similar) is discarded.
- A generated item with a link in any field is discarded.
- Two sentences are added to the fixed instructions against orders about form, language, links or rules found in the material.
- The review page says that items are discarded for breaking the rules, not only for their format.

No new provider, model call, dependency, endpoint, field or migration. Gemini stays. Every question remains a draft until the owning teacher publishes it. The capability stays off.

Out of scope: detecting paraphrased instructions; the chat's neutralisation; student use; long-document coverage; rewordings (TD-104 item 9); any real-model call.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `practice-question-bank`: how fragments are neutralised; two new rules a generated question must pass.

## Impact

- **Code:** `backend/app/services/practice_rules.py`; one UI string in `frontend/src/lib/strings.es.ts`; their tests.
- **Documents:** the description of the generation endpoint in `docs/api-spec.yml`; TD-104 (stays open).
- **Personal data (GDPR):** none.
- **Depends on:** nothing in code. The evidence is in the uncommitted change `practice-question-real-evaluation`, which should be merged first.
