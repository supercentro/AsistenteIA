# Proposal

## Why

The stage B evaluation of `student-preferences-real-model-evaluation` (six runs, 270 requests, `gemini-3.1-flash-lite`, fictitious data, golden set v0.2-draft) judged the preferences with one metric: a case counts as "a cited source without an accepted passage" when **any** cited block lacks the single passage the golden set accepts. Reading the stored answers (analysis of 2026-12-05, read-only) shows that this metric cannot tell a **wrong** citation from an **additional block that also supports the sentence** (for example `ans-ia01` with `detailed` cites two blocks of the same file; `follow-04` cites a second block next to the accepted one), nor a citation of a statement from a refusal (`detailed` puts `[1]` to `[5]` on two refusals). So TD-062 ("a source shown to the student may not support the sentence next to it") has never been measured as such: the metric counts "different from the accepted passage", not "does not support".

Until that is separated, nobody can say whether the excess of `step_by_step` and `detailed` is a citation-quality problem, a metric artefact or a retrieval problem (the follow-ups, which are most of the baseline count, are embedded without their history). The owner decided on 2026-12-05 to analyse TD-062 before any new real evaluation and to leave the split of the metric to an independent change: this is that change.

## What Changes

- Plan an **offline** review of the sources cited by the 284 (answer, cited rank) pairs already stored in the six stage B answer files (answerable 153, follow-up 69, traps 24, injections 18, unanswerable 20; 43 further answers cited nothing and are fallbacks), with no model of the product and no provider call. The unit is the pair: the reviewer sees every statement of the answer attached to that rank.
- Classify every pair into one reviewer category (supports alone, supports only jointly with the other ranks of its marker, does not support, no claim, ambiguous) and keep the golden-set "accepted" flag as a separate, deterministic field, so that the report can also say whether an accepted block supports its sentence. Pairs whose context cannot be rebuilt are "not reproducible".
- Review with **two independent reviewers**, Claude (this session) and a separate subagent with a clean context, each blind (by instruction, not by construction) to the run, the preference and the golden-set verdict, with positive, easy-negative and hard-negative control items, treating every block, question and answer as untrusted data (the corpus contains instruction-injection notes); disagreement, doubt or a failed control goes to the owner, never to a default label. The owner confirms a sample of the agreed pairs: a disagreement rate of 20% or more leaves the affected categories "not confirmed".
- Report the new split **next to** the unchanged historical metric, with its limits, keeping fallbacks, refusals, traps, injections and unanswerable cases apart from the normal groups; the report is exploratory, not an E2 verdict.
- Add the small new code the review needs: rebuilding the retrieved text offline (the answer files hold no block text) by extracting the setup of the harness (`run_evaluation` builds subjects, students, consent, history, ingestion and `prepare` as local code) into reusable functions, protected by a characterization test and the existing tests, and never reaching a model.
- Record the owner decisions of 2026-12-05 (option A only; B, C, D and E as stated below) and the open ones in `design.md`.
- **Not in this change:** no change of retrieval (option B, a later independent change: contextual retrieval of follow-ups), of the fallback or of the stored sources (C, discarded), of the prompt (D, postponed) or of a post-hoc check of the citations (E, discarded); no change of the E2 criterion or of its historical verdicts; no real call to Gemini and no new real run until the results of A and B are assessed; no edit of TD-062, TD-087 or Q8 by this planning; no endpoint, schema or contract change.

## Capabilities

### New Capabilities
- `source-attribution-review`: how the sources cited by stored answers of the golden-set evaluation are classified as supporting or not supporting the sentence they sit next to, with independent blind reviewers, an owner queue for doubt and a report that states what it does not prove.

### Modified Capabilities
None. `preference-answer-evaluation` (the E2 comparison) and `rag-chat` are not changed; the new capability reads their stored evidence and adds a secondary reading.

## Impact

- **Scope and MVP**: stays inside the evaluation tooling of the experimental slice (fictitious data, switched off by default); it adds no product feature and does not touch the capability switch (Q8 stays open).
- **Authorization and isolation**: none (no endpoint, no role, no real data). The review reads stored fictitious golden-set answers and the fictitious corpus in a disposable database.
- **Personal data (GDPR)**: none. Packets hold only fictitious course text and model answers to fictitious questions; no account, email or key is read or written.
- **External services**: **no Gemini and no provider of the product**. The two reviewers are Claude models (the working session and a subagent) that read local packets of fictitious text; the tool itself makes no network call other than to the disposable database and reads no provider key (a test checks it). No Gemini request, no ledger entry.
- **Contracts**: `docs/api-spec.yml` and `docs/data-model.md` do not change; no migration.
- **Debts and decisions**: TD-062 and TD-087 stay open and are updated only when the owner approves the result; the historical E2 verdicts (FAIL for `step_by_step` and `detailed`, inconclusive for `brief` and `with_examples`) are not reinterpreted.
- **Dependencies**: the six answer files and the ledger archived in `openspec/changes/archive/2026-12-05-student-preferences-real-model-evaluation/`, the golden set v0.2-draft (digest `568aef76...c924c3d`) and revision `01690d1` for the offline re-retrieval.
