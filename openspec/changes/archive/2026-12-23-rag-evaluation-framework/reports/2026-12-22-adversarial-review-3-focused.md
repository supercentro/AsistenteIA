# Step 7.7 - Focused independent review of N1 and TD-118

- Date: 2026-12-22. Reviewer: a new subagent with no context of the implementation (Claude Code). No
  provider call, no repository change.
- **Verdict: PASS WITH GAPS** (0 blockers, 0 majors). Spike: GO.

## N1: resolved
Executed with a local stand-in on the definitive spike input (148 of 148 requests): the relevancy input
equalled the standalone text (follow-ups) or the question in 20 of 20 calls, with no history in the
prompts; faithfulness still gets the history; without an approved standalone the case is refused or not
scored. The rewrites are faithful; `follow-07` adds "de Franco" (a reasonable reading that the owner
approved; it raised the reviewer's stand-in cosine from 0.73 to 0.82).

## TD-118 and score validity
No item is a blocker or major for the spike, nor for publishing a baseline as **indicative**.
- Correctness in F1 against short references is biased downwards: answers are 0.8 to 6 times as long.
- G6 shows detection of gross contradictions only; G5 measures repeatability at temperature 0.01.
- Self-preference may inflate faithfulness; no human label is negative.

## New minor findings (open, before a baseline)
| Finding | Where it goes |
|---|---|
| Relevancy mostly measures paraphrase distance, because golden questions avoid the key term (0.13 for an on-topic question on `ans-bd04`, reviewer's estimate with the local embedder) | TD-118 (9) |
| With strictness 1 a "noncommittal" flag sets relevancy to 0; `follow-08` has a partial disclaimer | TD-118 (10); read its trace |
| With today's approvals a baseline would score correctness on 10 of 32 and follow-up relevancy on 3 of 8 | Tasks 1.1 and 6.3 |
| `verify_offline.py` has no follow-up case, so nothing committed guards the adapter side of N1 | Add before the baseline |
| `2026-12-21-scoring-input-baseline.json` has no references | Export again before the baseline |
