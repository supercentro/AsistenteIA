# Design

## Context

- `backend/tests/evaluation/` already measures retrieval and citations through the production functions. `source_review/context.py` rebuilds the retrieved blocks of stored answers offline (`rebuild_contexts`, `check_answer`); on 2026-12-05 all 284 pairs of the six files were reproducible. No commit since revision `01690d1` touches `app/rag`, the chunk repository, `rag_service`, `prompt_builder`, ingestion or the golden set.
- The archived answer files hold answers, ranks and files, but no block text, latency or tokens.
- The baseline source is `2026-12-05-rag-evaluation-answers-01690d1.json` (preference `none`): 45 answers, of which 24 `answerable` and 8 `follow_up`. `2026-12-05-baseline-repeat-...` is its repeat.
- Existing limits: `rag-evaluation` caps the answers mode at 50 requests per run.
- The development host blocks some launchers (mypy, uvicorn); such steps run in a container.

## Goals / Non-Goals

**Goals:** reuse the harness and stored answers; keep the scoring library replaceable; count every request.

**Non-Goals:** a quality gate; a service or UI; measuring on real material; CI changes.

Later, as separate stories (owner, 2026-12-22): a comparative evaluation with DeepEval on the same cases, and a dashboard over the evaluation results. Neither is part of this change.

## Decisions

### D1. Two stages with a file between them
Stage 1 (backend environment, no network to Gemini) writes a *scoring input* JSON: question, history, answer, rebuilt blocks, reference, citation figures and digests. Stage 2 (isolated environment) reads only that file and scores it. It needs no database and imports no `app` module. Alternative: one process inside the backend environment; rejected because it forces the scoring libraries to resolve against the product lock.

### D2. Isolated project `backend/evaluation/`
Own `pyproject.toml` and `uv.lock`, not a dependency group: a group shares the lock and could move pinned production versions. It runs in a throw-away container; nothing is added to any image or to `docker-compose.yml`. Alternative: `pip install` on the fly; rejected (unpinned).

### D3. Logic in the harness, library behind a thin adapter
Ledger, caps, request counting, report, aggregation and comparison are standard-library code in `tests/evaluation/`, tested in CI with a fake judge. Only the adapter in `backend/evaluation/` imports the scoring library. `budget.py` today reaches `app` through `guards.py`, so the refusal error moves to a dependency-free module (same behaviour). Consequence: the adapter is not covered by CI; a contract test runs in the isolated container.

### D4. Tool choice by gates (spike)
RAGAS (0.4.4 per PyPI at planning time) is tried first. It is adopted if all gates pass:

| Gate | Passes when |
|---|---|
| G1 install | Resolves and locks in the isolated project on Python 3.12; `pip-audit` has no unfixed high or critical finding |
| G2 counting | Every HTTP request to Gemini is observed and can be refused at the cap, library retries included |
| G3 privacy | Telemetry disabled; no host other than the Gemini API is contacted |
| G4 Spanish | At least 9 of 10 cases scored on every metric (not measured, instead of failed, when only transient provider losses keep it under) |
| G5 stability | Mean absolute difference per case between two passes at most 0.15 per metric |
| G6 discrimination | Each of 4 deliberately unfaithful answers scores lower than its original |

DeepEval is tried only if a gate fails, after a new authorisation. The other library is not kept. The thresholds of G4 and G5 are proposals for owner approval.

### D5. Metrics
Faithfulness, answer relevancy with one generated question (`strictness=1`) and the local embedder of the product, and reference answer coverage. Context precision and recall are not added: Hit@k and MRR already measure retrieval with exact expected passages, at no cost. For follow-ups the judge receives the history and the question as one input.

Citation markers (decided by the owner after the spike run of 2026-12-22): the judge turned `[3]` into a claim "the information comes from source [3]" and counted it against correctness. For relevancy and correctness the judged answer drops every `[n]` or `[n, m]` (the pattern of the product) whose numbers are all ranks of retrieved blocks and that does not follow a word character, so `a[1]` stays. Faithfulness keeps them: the approved change did not include it, and its scores in the run were not affected. A citation written as a file name is not removed.

Reference answer coverage (owner decision of 2026-12-22, replaces factual correctness): the F1 of RAGAS against short references did not measure correctness (the real spike gave 0.0 to an answer that says what its reference says), and the library's `recall` mode does not fix it, because it still counts the answer's claims as its true positives. The adapter therefore runs only one direction: the reference is decomposed into claims, each is checked against the answer, and the score is the share found. It calls a private method of the locked `ragas` 0.4.4 (`_decompose_and_verify_claims`), checked by `verify_offline.py`. The metric key is `reference_coverage`, so no report compares it with the earlier one. References keep only what the question asks, because every claim of a reference is expected in the answer.

### D6. Judge model
Default `gemini-3.1-flash-lite`, approved by the owner on 2026-12-21 as an experimental judge (no request is authorised yet). It is the generator model: known free-tier limits and no new provider. The self-preference bias is stated in every report. A stronger judge is an owner decision before the baseline, because changing it later makes reports not comparable.

### D7. Budget
One ledger per purpose in this change's folder, with the reserve-and-settle logic of `budget.py`; one authorisation per run; 6 s between requests (15 requests per minute read on 2026-11-22). The judge ceiling is set per run by the owner and is separate from the 50 of the answers mode.

After the second review: follow-up relevancy uses an owner-approved standalone question (RAGAS only embeds the question, so a history distorted the cosine); faithfulness keeps the history. Requests are sent with temperature 0.01, topP 0.1 and safety filters off, so G5 measures repeatability at a near-deterministic setting and says little about stability under other settings. A real run refuses an input that does not match the committed golden set and approved texts: a guard against mistakes, not against tampering.

Owner decisions of 2026-12-22: the trailing source footer is removed from the judged text only (16 of 32 answers have one and the judge gets no file names or pages); abstentions are reported apart, so `ans-ia06` (an abstention) leaves the spike and `ans-ia04` enters; G6 asks for a drop greater than 0.15, the same size as the instability G5 tolerates.

After the review of 2026-12-22: one HTTP attempt per call with a 60 s timeout on `v1beta`; an empty or inconsistent intermediate output is not a score; four metrics in a row without a result stop the run; a stop by the provider or the cap leaves the gates "not measured". The spike case `follow-02` (an abstention) is replaced by `follow-05`.

Requests per case, checked on 2026-12-21 against a local stand-in of the API: faithfulness 2, relevancy 1, and at that date factual correctness 4 (both directions of F1), 7 in all. Since the coverage decision (D5): faithfulness 2, relevancy 1, reference coverage 2, 5 in all. Retries or longer real answers can only be counted by the spike; the cap is hard.

Estimates made before the spike, at 7 requests per case (kept as the record; the current baseline figures are below the table):

| Run | Generator | Judge (estimate) | Ceiling proposed |
|---|---|---|---|
| Spike RAGAS: 10 cases x 7 x 2 passes, plus 4 controls x 2 | 0 | 148 | 165 |
| Spike DeepEval, only if RAGAS fails a gate (10 cases, about 8 each) | 0 | 80 | 110 |
| Baseline: 32 cases x 7 | 0 | 224 | 250 |
| Optional repeat of the baseline for noise over all cases | 0 | 224 | 250 |
| Optional latency and token baseline (new answers run) | 45 | 0 | 50 generator |

Current baseline, at 5 requests per case: **32 cases x 5 = 160 judge requests, 0 generator**, proposed cap 200 (ceiling of the mode 250); an optional repeat costs the same. The free-tier daily limit read was 500. The baseline is not started if the spike measures more requests per case than its ceiling allows.

Retries, stop and resume (decided by the owner after the run of 2026-12-22, which lost 4 of 20 requests to `503` and a timeout and stopped at two failures in a row): one retry per transient failure after 30 s, counted against the cap; stop after three failed calls in a row (at most six requests on a full outage); no other status is retried. The logic is in the harness (`gate.py`), so CI covers it; the adapter only supplies one attempt. A resumed run reads the trace and a `run.json` fingerprint of the earlier directory and reuses its outcomes; the run of 2026-12-22 has no fingerprint and cannot be resumed.

After the fourth review (2026-12-22, applied on the owner's decision): the fingerprint also records the kind of endpoint, and a real run must state its revision. Each trace entry carries an outcome: `scored` and `unusable` are final and carried over, `lost` (transient provider failure) and `not_sent` (cap) are asked again, so resuming cannot be used to repeat a bad result until it looks good. A gate reads not measured only when the best values of the lost scores would pass it: G5 takes a lost pair as a gap of 0, G6 takes a lost original as 1 and a lost control as 0. Lost metrics do not count towards the four unusable results. The trace and `run.json` are replaced whole. Resuming an older directory than the last one forgets the outcomes of the later runs: nothing tracks the chain (TD-118).

Owner decision of 2026-12-22 for the second spike run: the ceiling of the spike goes from 165 to 200 requests (148 planned, 52 left for retries), and every report states whether the judge was real. The ceilings are 200 (spike) and 250 (baseline). A run that reaches its cap or is stopped needs a resume, which is a new authorisation. Raising a ceiling is an owner decision.

### D8. Latency and tokens
The harness gives the production wrapper a new `CallReport` per call (`tests/evaluation/llm.py`), so usage is read by the same code as in the product; its call counter times each call apart from the pacing pause. `app/` is untouched. Retrieval latency is timed around the read phase and needs no request. Generation figures of the baseline need the optional answers run, because the stored answers have none; without it they are verified with the fake model only and reported as absent.

### D9. References
Drafted in `reference-answers.md` of this change from the fictitious corpus. After approval they become `backend/tests/evaluation/references/v0.2.json`, outside `golden_set/`, so the digest does not move.

Partial material coverage (owner decision of 2026-12-22, case `follow-03`): a reference entry may carry `material_note`. The reference claims only what the corpus says; the note travels with the exported case and is listed in the report notes. It is not sent to the judge, does not change a score or a mean, and is not part of the reference digest (which covers the texts that are compared).

### D10. Comparison
Deterministic metrics: any drop is a regression. Judged metrics: a difference above the repeat noise measured in the spike (G5) is flagged for review. Exit code informs; nothing calls it from CI.

## Risks / Trade-offs

- [Injected text of the corpus appears in retrieved blocks and may steer the judge] → structured output only; an unparsable result is not scored; the affected cases are listed.
- [Same model judges itself] → D6 statement, G6 controls, human contrast.
- [Human labels are weak ground truth: 49 owner decisions identical to earlier AI proposals, and per citation instead of per answer] → reported as a limit, not as validation.
- [One author wrote cases, references and part of the corpus] → the owner validates references; figures describe regressions, not quality on real courses (TD-067).
- [The library hides requests or retries] → gate G2 rejects it.
- [The free tier returns 503/504, as on 2026-11-23] → one retry, stop after three failed calls, resume; partial reports are marked and are not a baseline.
- [Isolated environment needs CPU torch for the embedder and is large] → throw-away container; product images unchanged.
- [`pip-audit` in CI does not see the isolated lock, and the workflow is not modified] → run by hand in the change and recorded as debt.

## Migration Plan

No deployment. Rollback removes the new modules and `backend/evaluation/`. All runs use a disposable PostgreSQL container on its own network; the owner's stack (ports 5173 and 8000) and its database are not used.
