# Design

## Context

See `proposal.md` for the motivation and the closed decisions. Facts of the current code (`main` at e7a52ca):

- `RAGService.prepare` embeds **only** `message`, then searches with `chat_top_k` (5) and keeps chunks with similarity ≥ `chat_relevance_threshold` (0.3). The history is read **after** retrieval and **only when a chunk is relevant** (`_load_history`, last `chat_history_messages` = 10 messages, scoped by conversation and student). A refusal turn therefore reads no history.
- The embedder is `paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensions, `max_seq_length` 128: text beyond about 128 tokens is cut **at the end**; the vector is a mean over the tokens.
- The offline harness (`backend/tests/evaluation/`) runs the production `prepare` through `prepare_case` with the real embedder on a disposable PostgreSQL with pgvector. It derives every top-k and threshold row from **one** wide run (top-k 8, threshold 0) by cutting the ranking, and checks that the derived ranking equals the production one.
- Baseline of 2026-11-20 (golden set v0.1/v0.2-draft, dirty tree): follow-ups n = 8, Hit@5 75 %, Hit@1 38 %; self-contained n = 45, Hit@5 93 %; 60 % of the unanswerable questions pass the threshold 0.3. With n = 8 one case is 12.5 points: **the earlier set cannot prove an improvement**. The harness has no precision metric and no case of an independent question asked after an unrelated turn; this change adds them.

Revised on 2026-12-09 after the independent adversarial review of the planning (`reports/2026-12-09-planning-adversarial-review.md`, verdict FAIL with 6 Major): D1 to D8 below answer F1 to F13 of that review.

## Goals / Non-Goals

**Goals:**
- Raise the retrieval of follow-ups using the previous turn, with a local embedding only, and prove it (or reject it) with a paired offline comparison that is **frozen before it is run**.
- Show that independent questions, refusals and isolation do not get worse.
- Keep production behaviour reversible with a switch (`CHAT_RETRIEVAL_CONTEXT`, off by default) and **identical to today when it is off**.

**Non-Goals (closed or outside this change):** query rewriting with a model, hybrid search, reranker, a new embedding model, changes to the prompt, to the sources (TD-062), to the API, the schema or the grants, the answers baseline with the real model (task 3.3b), chains of more than one previous turn, and any use with real students.

## Decisions

**D1. Variants (D-Q1, approved: these three only).** The previous turn of the **same conversation** is the last user question before the current one and the assistant message that followed it.
- **V1** the previous question. **V2** the previous question plus the first sentence of its answer. **V3** V1 only when the question alone retrieves with low confidence.
- **Selection rule, frozen** (F2c): among the variants that meet the development criteria, the largest net gain on development follow-ups at Hit@5; ties by simplicity V1, then V2, then V3. If none meets them, nothing is chosen, the held-out part is **not** run, the capability stays off and the alternatives are presented (no widening of the scope).

**D2. The text and its bounds** (F5, F7). Text = current question, a newline, then the context. The previous question counts at most 150 characters; the sentence of the answer at most 150; the whole context at most 300 characters (about 75 tokens), so the question keeps the first positions of the 128-token window. Sentence of the answer: citation markers `[n]`, `[n, m]` removed; heading, list and quote symbols removed; the first non-empty line; cut at the first `.`, `!` or `?` followed by a space; bounded. Known limits, reported as limits and not hidden: an abbreviation such as "p. ej." ends the sentence early; a very short question ("¿Y el sesgo?") plus context is dominated by the context after mean pooling (the order only decides what is cut); a question that alone exceeds the window gets no effect from the context. The text of the answer is model output derived from teacher documents (untrusted): it only ever reaches the local embedder, bounded, never the prompt, the storage or the logs. The blend of two embeddings (`α·e_current + (1-α)·e_previous`) is documented as the fallback if concatenation fails, **not evaluated here** (a new decision would be needed).

**D3. A previous refusal gives no context** (F4b, decision inside the approved scope). When the stored answer of the previous turn is the controlled "no material" answer, the previous turn contributes **nothing** (neither its question nor its answer): its question found nothing relevant, so adding it can only add noise. The next turn is retrieved from its own question alone.

**D4. Order of reads, only when the capability is on** (F6). With `CHAT_RETRIEVAL_CONTEXT=none` the order and the reads are exactly today's: history after the retrieval and only when a chunk is relevant (a test fixes the call order). With a variant and a conversation id: the history is read **inside the read transaction, after the consent, enrolment and conversation checks and before `rollback()`**, once, and the prompt reuses it (kept only if something is relevant). This is a deliberate difference documented in the spec: a failed read fails the turn, also on a turn that would end in the controlled refusal. The embedder still runs with no open transaction (a test checks `rollback` before the first embedding). If the window of `chat_history_messages` holds no user message (values 0 or 1, or a window that starts at an answer) there is no context: the capability does nothing rather than reading more. Documented in `.env.example`.

**D5. V3 gate is absolute** (F3). V3 keeps the question alone when the best chunk of its search has similarity ≥ `V3_CONFIDENCE_SIMILARITY`, an absolute constant independent of the relevance threshold and of top-k, so the wide run of the harness takes the same branch as production and the derived ranking equals the production one (checked per variant, per case). It costs one more embedding and one more search when the gate is not met (measured by the latency criterion). **Calibration (D-Q2, frozen):** the constant is chosen on the development part only from the grid {0.45, 0.50, 0.55, 0.60}: highest net gain of V3 on development follow-ups among the values with at most 1 lost independent development case; ties by the lowest value. The chosen value is then written in the code and recorded before the held-out part is run.

**D6. Evaluation protocol, frozen before any arm runs** (F1, F2). `reports/frozen-protocol.md` records, before the first measurement, the sizes, the criteria and the rules of this section, the SHA-256 of this file and of the golden set `v0.3-draft`.
- **Golden set v0.3-draft (D-Q3)**: 78 cases added, fictitious. Development: 16 follow-ups (the 8 earlier plus 8), 8 independent-after-unrelated, 6 unanswerable-with-history. Held-out: 24, 12, 10. `limits`: 10 tagged cases (chain, topic switch, very short question, long or bulleted answer, injection echo, no lexical overlap, long question, previous refusal), reported apart and **never** in a criterion or the selection. Split fixed by position before measuring. One third of the previous answers have several sentences and one in seven a heading and bullets.
- **Separation enforced by the command** (`python -m tests.evaluation.context_comparison`): `--part dev` loads only development cases (and the cases with no part, which have no history); `--part held_out --variant X` measures `none` and X, writes a lock file with X and the digest of the set and refuses any other variant or set. There is no way to run the held-out part with all variants.
- **Baseline**: the arm `none` is measured in each run on the current revision; the development baseline is measured first, the held-out baseline only in the held-out run.
- **Criteria, counted in cases** (`context_comparison.py`: `MIN_SIZES`, `NET_GAIN`, `evaluate_gate`). A group smaller than its minimum is **inconclusive** and the gate cannot pass on it. Held-out minimum sizes: 24 follow-ups, 12 independent, 10 unanswerable-with-history (development: 16, 8, 6).
  1. Follow-ups at Hit@5: gained − lost ≥ **5** and the exact one-sided sign test p ≤ **0.05** (development: net ≥ 3, no test, selection only).
  2. Follow-ups at Hit@1: gained − lost ≥ 0.
  3. Precision of the kept chunks of follow-ups: not more than **0.03** below the baseline.
  4. Cases with no history: ranking by (file, chunk index) identical in both arms, all of them.
  5. Independent after an unrelated turn: at most **1** case lost at Hit@5 and at most 1 at Hit@1.
  6. Unanswerable with history: the number that keep a chunk above the threshold is at most the baseline **+ 1**; the distribution of the best similarity is reported for both arms.
  7. Isolation: 0 violations in every arm; denied cases denied.
  8. Zero model calls (the model is a fake with a cap of 0), no provider client built, the ledger file untouched.
  9. Latency: the median time of `prepare` for turns with a history is at most **30 ms** above the baseline on the same machine.
  10. Contract: no diff in `docs/api-spec.yml`, `docs/data-model.md`, `backend/alembic/` or grants; `alembic check` clean; the three CI jobs green.
- **What a pass means**: a descriptive count with an exact sign test on one small, single-author set; it is evidence of a relative improvement on this set, **not** of quality on real courses (TD-033, TD-067). Passing never switches the default (D-Q5).
- **Reproducibility** (F8): runs are compared by (file, chunk index), not by chunk id; the report records revision, set version and digest, embedder, torch version and thread count, the settings of the arms and the V3 constant; two consecutive runs must give identical rankings; the approximate index is recorded in the report. The command has its own entry point with no `--llm`, `--mode` or ledger option and builds the fake model with the provider key set to `None` (F9).

**D7. Evidence limits kept visible** (F2d, F13). The same assistant wrote the variants and the cases; the owner has not reviewed v0.3-draft (pending). The 8 earlier follow-ups share one shape. The `limits` cases cover chains, topic switches and unfavourable shapes and are reported apart as known limits of "previous turn only"; chains of more than one turn are not a goal.

**D8. Privacy and logging** (F11). The built text is a local variable of `prepare`: it is not put in `RetrievedContext`, not logged and not stored. A test checks that an embedder failure leaves no log record with the question or the context. The history read is scoped by conversation and student, after the conversation was resolved with the subject; adding the subject to the query itself would be a repository change and is not needed.

## Risks / Trade-offs

- [A context pulls an independent question toward the old topic] → criteria 4 and 5, V3, and the `limits` cases.
- [A context makes an off-topic question look relevant and the cheap refusal is lost] → criterion 6, the best-similarity distribution, a test that the refusal still skips the model, and a previous refusal contributes nothing (D3). The 0.3 threshold was calibrated on single questions; a combined text shifts the similarity: reported, not retuned in this change.
- [Overfitting and leakage] → frozen protocol, held-out run once with a lock, development only for choices, three variants, a grid of four values, `limits` outside every decision; residual: one author, owner review pending.
- [The set is small] → inconclusive below the minimum; the sign test can fail a real but small gain, and that is the intended direction of the error.
- [The history read before the retrieval adds a read and a failure mode on the refusal path when the capability is on] → documented difference (D4); off by default.
- [Environment] The comparison needs Docker with PostgreSQL and the embedding model offline; the command is documented.
- **The change touches chat/RAG: the adversarial review is mandatory before archive** (`docs/base-standards.md` §9.8); the planning review is recorded and its re-review is part of task 0.3.

## Migration Plan

No data or schema migration. Deploy = the code with the setting at `none`. Switching the default is a separate owner decision after the report; rollback is setting `none`.

## Open Questions

None that change the specs, the approach or the tasks: D-Q1 to D-Q6 are decided; the numbers of D6 are frozen before the first measurement (D-Q4) and recorded.
