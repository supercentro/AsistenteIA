# Proposal

## Why

The quality screen shows stored figures but says nothing about whether a run is worse than its reference, and a better average can hide that fewer questions were answered. Retrieval, which can be measured without any provider, has no regression check at all. Jira KAN-8, phase 1 of 2; decisions D1 to D5 approved by the owner on 2026-12-25.

## What Changes

- A regression assessment of every stored judged run against the reference run of its comparability series, shown on «Calidad de IA». It never declares a satisfactory result with an incomplete run or uncalibrated thresholds, and an answered case that becomes an abstention is a regression whatever the averages do. Observed regressions are kept apart from runs that are incomplete because of technical failures.
- A command that compares a retrieval-only evaluation report with a committed per-case reference and reports regressions. Local embedder; no model provider.
- The harness report records the retrieval outcome of each case, not only the aggregates.
- The manifest of the quality data replaces `noise` with `calibrations` (per series and metric). The shipped list is empty: nothing is calibrated yet.
- One reference run per comparability series instead of one per engine.

Out of scope (phase 2, a separate OpenSpec change): running the judged pipeline, generating new answers, RAGAS or DeepEval runs, noise measurement and calibration values, adding real runs, resumption, budget. Also out of scope: any Gemini call, changes to the CI workflow, running evaluations from the product, retrieval figures on the screen, a gate that blocks merges. No database change.

With the data shipped today (one run per engine, each the reference of its series) the screen shows «Referencia» and «Umbrales sin calibrar»; the other states are exercised with synthetic fixtures until phase 2.

## Capabilities

### New Capabilities
- `rag-regression-detection`: deciding whether an evaluation got worse than its reference, for deterministic retrieval outcomes and for stored judged results.

### Modified Capabilities
- `ai-quality-dashboard`: runs carry and show their assessment; the word «regresión» is allowed for a run assessment under those rules, while a single changed score stays «Para revisar».

## Impact

- **Scope (base-standards §8):** inside it. The `admin` role still reads only stored results of the fictitious golden set; the assessment is derived on reading and nothing is stored. §8 does not change.
- **Authorization and isolation:** no new operation and no new role. The existing operations keep their checks. No database read beyond authentication.
- **Personal data:** none. Figures and case identifiers of the fictitious set.
- **External services:** none. No Gemini call in any path or test.
- **Contracts:** `docs/api-spec.yml` gains `assessment` in the run summary. `docs/data-model.md` does not change.
- **Code:** `backend/app` (quality schemas, repository, service and a new assessment module), `backend/app/quality_data/index.json`, `backend/tests/evaluation/`, the quality page components and texts. No new dependency.
