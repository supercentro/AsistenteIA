# Design

## Context

See `proposal.md`. Current state:

- `backend/tests/evaluation/judge/results.py` produces `quality-results/1`: header, per-case scores, error types, abstention flag, aggregates, requests and judge tokens. It never holds a text of a case.
- Two such files exist, under `openspec/changes/archive/`: `ragas-baseline-quality-results.json` and `deepeval-results.json`, 32 cases each, 4 abstentions each. `openspec/` and `backend/tests/` are not in the image.
- `comparison.py` compares two scoring reports (not this format) and lives under `tests/`.
- `admin` has one screen, `/admin/usage`, with the same switch pattern this change follows.

## Goals / Non-Goals

**Goals:** show stored results faithfully, with their limits stated on screen; make a second run addable by a reviewed pull request.

**Non-Goals:** see "Out of scope" in `proposal.md`. No redesign of the application shell.

## Decisions

1. **Data in `backend/app/quality_data/`** (owner decision D1). The two archived result files are copied unchanged, plus `index.json`. The image copies `app/` already and the development compose mounts it. Alternative (table and CLI import) rejected: migration, grants and more tests for two files.
2. **Manifest.** `index.json` lists each run: file name, `baseline`, and optional `presentation` facts that `quality-results/1` does not carry: `decision` (`go_limited`), `retries`, `not_classified` (cases whose error classification failed, which `quality-results/1` shows as an empty list), `controls {detected,total}`, `label_agreement {agreed,total,labels_origin}`; and per metric `noise`. It is written by hand, so a test SHALL derive the same values from the archived trial report and traces (retries: `ReadTimeout` entries, RAGAS 0, DeepEval 2; controls: gate E6; agreement: 32 minus `disagreements`) and fail on any difference. A second test keeps the copied result files identical to the archived ones. Alternative (extend the results schema) rejected: it would mean regenerating archived evidence.
3. **Layering** per `docs/backend-standards.md`: a repository reads and validates the files with strict Pydantic models; a service computes counts and comparisons; the router uses a dependency like `require_usage_dashboard` (role first, then switch). Files are read per request: they are small and there is no cache to invalidate. File names come from the manifest only and must be plain names inside the folder; `run_id` is matched against loaded runs and never used in a path.
4. **Comparison logic is written in the service**, following `comparison.py` (same producer fields: golden set digest, reference digest, judge model, engine, engine version, metric settings, endpoint). `app/` must not import `tests/`. The duplication is recorded as technical debt. A change for review is `abs(after - before) > noise` (0 when undeclared) or a lost score.
5. **DeepEval abstention scores are withheld by the API** (`score: null`, `withheld: "abstention"`), not only hidden by the interface, and take no part in comparisons (condition of the KAN-6 decision). RAGAS abstention scores are returned and labelled.
6. **One list response feeds the summary**: run summaries with aggregates, counts, consumption and presentation facts. Case counts come from the baseline runs; if two baselines disagree on cases or abstentions the card says they differ by engine instead of picking one.
6b. **Comparability series** (resolves TD-120 (6)). The service builds one list of producer fields and uses it both to name the differing fields of a comparison and to give each run an opaque `series` (a digest of those values): two runs share it exactly when they are comparable. The interface groups histories by it and shows the series only when an engine has more than one. Each compared metric carries `scored` and `total` per side and `same_cases`, computed from the identifiers of the answered cases that have a score.
7. **Visual design.** Tokens of `docs/frontend-standards.md` §4.1, `PageHeader`, the state components and `ColumnChart` (given an optional format and scale) are reused. `MetricCard`, `ShareBar` and `Breadcrumbs` were planned and are not used: the first has no caption and another layout than the mockup, the second writes percentages and the scores are 0 to 1, and the third is built for the routes of a subject. The cards, score bars and breadcrumb of this screen are local, with the same tokens. `Tabs` is a small accessible `tablist` of our own with the tab in the query string; no new library.
8. **Deviations from the mockups**, each needing the owner's eye at approval:
   - «Casos del banco» becomes «Casos evaluados»: the golden set holds more cases than the 32 judged ones (trap and unanswerable cases are not judged).
   - The DeepEval date shows as recorded in its file, 2026-12-24 (UTC), with «(UTC)»; the mockup shows 23/12 (local day).
   - The agreement card adds «incluye abstenciones»: two of its three disagreements are abstentions, while the same panel says abstentions are excluded from the score.
   - «Controles negativos detectados» means the score dropped by more than 0.15 (gate E6); the error type was identified in 11 of 12.
   - The sidebar keeps the KAN-2 shell (collapse control, «Sesión de …»). It gains only the «Administración» heading; the avatar block of the mockup is not built.
   - Only «Resumen» is mocked. The other three tabs reuse its components and the existing table and state patterns.

## Risks / Trade-offs

- [Figures read as accuracy] → fixed notice, metric captions, no pass mark, TD-118 and TD-119 limits on screen.
- [Manifest drifts from evidence] → the derivation tests of decision 2.
- [One run per engine, so history and comparison are empty] → explicit empty states; comparison logic is tested with synthetic fixtures that never ship.
- [Adding a run needs a code release] → accepted (D1); documented procedure.
- [Comparison rules duplicated with the harness] → technical debt entry, a test that runs both on the same figures and a test that both name the same producer fields.
- [A new run added with hand-written facts that nothing checks] → tests fail when a run has no archived source, when a value of the manifest is not in the table of derived values, when a noise is declared or when an engine has two baselines. The table is kept by hand: adding a value to it without writing its derivation is for the review to catch.

## Migration Plan

No schema change. Deploy with both switches off; turn them on in backend and frontend. Rollback: switches off.
