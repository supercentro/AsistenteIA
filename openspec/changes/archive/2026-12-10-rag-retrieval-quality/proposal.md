# Proposal

> **CLOSED WITHOUT ADOPTION (owner decision, 2026-12-10).** No variant (V1, V2, V3) met the acceptance criteria; the held-out part was not run; `CHAT_RETRIEVAL_CONTEXT` stays `none` and none of it is to be activated or published. The text below is the plan as it was approved, kept as history. Read `closure.md` first.

> Planning of 2026-12-09, revised after the independent adversarial review of the planning (`reports/2026-12-09-planning-adversarial-review.md`). **Implementation of the harness, the golden set and the offline measurement authorised by the owner on 2026-12-09; the capability stays off by default.** Decisions already closed by the owner (R-D6, 2026-12-09): the retrieval may be contextualised with the previous turn **only**; no query rewriting with a model, no hybrid search, no reranker; evaluation **offline only**, with no call to Gemini and no use of the request quota; the API, the database schema, the grants and the existing contracts stay as they are. This document does not reopen them.

## Why

A student's follow-up ("And how does the one without labels work?") is embedded alone, so retrieval ignores the conversation. In the retrieval baseline of 2026-11-20 (`rag-golden-set-evaluation`, top-k 5, threshold 0.3, real embedder) the follow-ups reach Hit@5 75 % (6 of 8) against 93 % for self-contained questions, and Hit@1 is 38 %. When the right passage is missing the model answers poorly or refuses, so the weakest point of the core flow is the second question of a conversation. The harness that measures it already exists, it needs no model and it costs nothing, so the change can be proved or rejected with numbers.

## What Changes

- **Contextualised query**: when a conversation already has a previous turn, the text embedded for retrieval is built from the current question **plus the previous turn** (candidate variants in `design.md`), with a local embedding only. Without a previous turn the behaviour is identical to today.
- **A switch to compare and to roll back**: the evaluation runs both arms (current and contextualised) on the same fixture; the production default stays on today's behaviour until the owner approves changing it after the evidence (D-Q5).
- **Evaluation**: a dedicated offline command gets a paired comparison against the baseline: Hit@5, precision of the kept chunks, MRR and regressions on independent questions, over a golden set extended for this purpose (D-Q3), with a development part, a held-out part used once and a frozen gate (`design.md` D6). No Gemini call, no ledger movement.
- **Not changed**: the prompt, the model, the generation, the citations, the stored data, the endpoints, the migrations, the grants, the frontend.
- Out of scope (closed): query rewriting or any extra model call, hybrid lexical search, reranker, a change of embedding model (TD-024), history-aware answers, source attribution (TD-062), real students, deployment.

## Capabilities

### New Capabilities
- `retrieval-quality-evaluation`: the reproducible offline comparison of retrieval with and without the context of the previous turn (metrics, pairing, acceptance gate, no external calls).

### Modified Capabilities
- `rag-chat`: adds the requirements that say which text drives the retrieval of a follow-up, that nothing else about the turn changes (isolation, no-material rule, cost, contract) and that the previous turn never leaves the student's own conversation.

## Impact

- Code (when implemented): `backend/app/services/rag_service.py` (query text and order of the history read), possibly `backend/app/core/config.py` (one setting, D-Q6) and its documentation in `.env.example`; `backend/tests/evaluation/` (paired comparison, precision, new case kinds); the golden set (new cases, version bump).
- Authorization and isolation: the history read stays scoped by conversation and student, after the enrolment and conversation checks; the search stays scoped by subject and acting student. The previous question is the student's own text in their own conversation and goes only to the local embedder; nothing new is stored, logged or sent to a provider.
- External services: none. `docs/api-spec.yml` and `docs/data-model.md`: **no change expected**; if the implementation proves otherwise, stop and ask. No migration, no grants, no dependency.
- Documentation: `docs/development_guide.md` (how to run the comparison), `docs/technical-debt.md` (TD-033, TD-062 notes and the residual risks of this change).
