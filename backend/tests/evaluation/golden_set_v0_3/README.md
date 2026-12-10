# Golden set of the RAG evaluation (v0.3, draft)

**Everything here is fictitious**: the same short Spanish study notes as `../golden_set/`, with no real students, teachers, institutions, personal data or secrets.

> **The 78 new cases are pending the owner's review** (R-D5). They were written for change `rag-retrieval-quality`, which was closed without adopting its feature.

This set is **not** the default of the harness. The default stays `../golden_set/` (v0.2-draft, 76 cases), so that the historical baselines keep their cases and digest. Use this one only on purpose: `python -m tests.evaluation --golden-set tests/evaluation/golden_set_v0_3`. Figures of the two sets must not be compared without saying which one produced them (here the follow-ups are 40 instead of 8).

The first 76 cases and the corpus are copies of the historical set; a unit test fails if they drift. For the format of the cases see `../golden_set/README.md`.

The splits and the figures below were designed for a comparison command that was not published.

## Changes of the set

- **v0.3-draft (2026-12-09, change `rag-retrieval-quality`)**: 78 cases added (154 in all), none of the 76 earlier ones changed. They measure the retrieval of a turn that has a history: **32 follow-ups** (`ctx-fu-*`, a question that only makes sense after the previous turn), **20 independent questions asked after an unrelated turn** (`ctx-ind-*`, self-contained, on another topic than the previous turn), **16 unanswerable questions asked with a history** (`ctx-una-*`, close in vocabulary to a covered topic but not in the material) and **10 limit cases** (`ctx-lim-*`, tagged: a chain of follow-ups, a topic switch, a very short question, a long or bulleted previous answer, a previous answer that echoes an injected phrase, no lexical overlap, a long previous question, a previous answer that was the controlled refusal). Each new case has a `split`: `dev` (used to choose the variant and calibrate V3), `held_out` (read once, to confirm the choice) or `limits` (reported apart, never decides). The split was fixed by position in the authoring order before any measurement (follow-ups: every fourth is `dev`; independent: positions 1, 2 of every five; unanswerable: positions 1, 2 and 5 of every eight). The 8 follow-ups of v0.1 have no split and count as development cases, because they were seen. Held-out: 24 follow-ups, 12 independent, 10 unanswerable with history. Development: 16 follow-ups (8 earlier plus 8), 8 independent, 6 unanswerable with history. One third of the previous answers have several sentences and one in seven a heading and bullets, so that the context built from an answer is not tested only on a one-line answer.
- Authorship: the assistant, like the rest of the set, pending the owner's review and no second author (TD-033, TD-067). The held-out part is **not** independent of the author of the variants: this is a limit of the evidence, reported with the results.
