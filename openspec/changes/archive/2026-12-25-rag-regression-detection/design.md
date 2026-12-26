# Design

## Context

See `proposal.md`. Current state:

- `app/services/rag_quality_service.py` computes the series of a run, compares two chosen runs over `quality_data/` files and uses `noise` from `index.json` (empty).
- The harness report (`tests/evaluation/report.py`) holds retrieval aggregates per (top-k, threshold) row and isolation violations; per-case outcomes are computed in `metrics.py` and discarded.
- `tests/evaluation/judge/comparison.py` flags any lower aggregate; it cannot see a loss offset by a gain.
- `backend/tests/` and `openspec/` are not in the product image.

## Goals / Non-Goals

**Goals:** verdicts that cannot be satisfied by averages; every state testable with synthetic data.

**Non-Goals:** see `proposal.md`, "Out of scope".

## Decisions

1. **Status precedence:** `not_comparable`/`no_reference`/`reference` are decided first; then `regression` > `incomplete` > `uncalibrated` > `review` > `ok`. The response also carries `calibrated`, `coverage_complete` and every finding, so the top status hides nothing.
2. **Assessment in a new pure module** `app/services/rag_quality_assessment.py`, called by the existing service. It is not shared with the harness (the application never imports the tests).
3. **No new endpoint.** `assessment` is added to the run summary; `/runs` already returns every run, so a `/history` operation would repeat it. This departs from the wording of KAN-8 and needs the owner's approval with these artifacts.
4. **Response shape:** `assessment {status, reference_run_id, calibrated, coverage_complete, incompatible[], lost_answers[], gained_answers[], missing_cases[], lost_scores[{case_id, metric}], reference_missing_cases[], reference_unscored[{case_id, metric}], review_cases[{case_id, metric, before, after}], metrics[{metric, paired_cases, reference_mean, run_mean, noise, threshold}]}`. Unknown values are `null`, never 0.
5. **Coverage is 100 % of the reference.** A configurable minimum would be one more uncalibrated number. The reference must be whole too (added after the adversarial review, approved by the owner on 2026-12-25): an answered case without a score, or a case that only other runs of the series hold, would leave part of a run unchecked while it read `ok`. A new answer without score is a gap for the same reason.
5b. **Observed versus technical.** Only what a run records is observed: an abstention, a score, a retrieval outcome. `quality-results/1` does not say why a case is absent (the export also drops a case with no retrieved block, which is a real failure), so an absent case is `missing`, never a lost answer. `coverage_complete` is false for it whatever the status. Phase 2 records the reason per absent case and may classify it then.
6. **`calibrations[]` replaces `noise`:** `{series, metric, noise, mean_drop_threshold, run_ids[]}`, each entry validated on its own. A test keeps the shipped list empty: phase 2 must bring the evidence and its derivation test together with the first entry. The manual comparison reads noise from the same entries.
7. **Reference per series:** `baseline: true` in the manifest, at most one per series.
8. **Retrieval:** the report gains `outcomes[]` (`case_id, kind, hit_rank, refused, passed, denied, leaked`) at the default (top-k, threshold). `tests/evaluation/retrieval_regression.py` compares it with `tests/evaluation/retrieval_reference.json`. Identity is golden set digest and embedder kind (`local` or `fake`); top-k, threshold and embedding model are what is under test, so they are reported, not blocking. The embedding model name is added to the report header.
9. **Retrieval calibration is repeatability:** two separate runs with identical outcomes. It is not a statistical threshold.
10. **The committed reference** is produced with the local embedder on a disposable `_test` database following `docs/development_guide.md`, and reviewed by the owner in the pull request.

## Risks / Trade-offs

- [A generator may abstain by chance, so a lost answer can be noise] → accepted on purpose (conservative, informative only); phase 2 measures how often it happens and any relaxation is an owner decision.
- [One missing judge score makes a run `incomplete`] → intended; phase 2 resumption asks again for lost scores.
- [A case dropped because retrieval returned nothing reads as missing, not as regression] → never satisfactory and listed by case; the retrieval check reports that loss as observed; phase 2 records the reason.
- [`ok` is unreachable with shipped data] → stated on screen as uncalibrated.
- [Retrieval check is manual, since CI has no embedding model and the workflow is not changed] → CI covers the comparison logic with synthetic reports; record as technical debt.
- [The reference is platform-sensitive if similarities sit at the threshold] → the two-run rule on the documented container; a difference elsewhere is visible per case.

## Migration Plan

No schema change and no new switch: both existing quality switches cover the screen. Backend and frontend are deployed together (the summary gains a field). Rollback: revert.
