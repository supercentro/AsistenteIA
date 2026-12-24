# Proposal

## Why

The judged metrics of KAN-5 do not say whether an answer is right: reference answer coverage does not drop when an
answer adds or reverses statements (TD-118). A change of prompt, model or retrieval cannot yet be checked for
correctness regressions (Jira KAN-6).

## What Changes

- Add a judged **correctness** metric with DeepEval (G-Eval, fixed evaluation steps) over the **archived** answers of
  2026-12-05 and the 32 approved references of golden set `v0.2-draft`, without generating answers again.
- Add **error detection**: 12 deliberately wrong control answers, and a type for each error found (contradiction,
  unsupported addition, omission, wrong abstention).
- Add a **correctness label** per case, given before any judged score exists, contrasted with the judge. By the
  owner's decision of 2026-12-23 (experimental evaluation only) the labels are **AI-assisted**: an independent subagent
  assigns them without access to any RAGAS or DeepEval score. They are never presented as human validation.
- Publish a correctness baseline and compare later runs with it. It informs and blocks nothing.
- Add a versioned, engine-neutral **quality results** file for RAGAS and DeepEval runs, so that a later dashboard has
  one format to read. No dashboard is built.
- Keep DeepEval in its own project with its own lock; move the request-counting transport to shared harness code.
- End with a recommendation: keep DeepEval next to RAGAS, or drop it.

Judge: `gemini-3.1-flash-lite` (owner approval of 2026-12-23), the model that generated the answers, so it may favour
them. Every report states it.

Out of scope: dashboard, UI, endpoints or database; any change under `backend/app` or `frontend/`; faithfulness and
relevancy with DeepEval (they stay in RAGAS); golden set `v0.3-draft`; generating new answers; generator latency and
tokens; real judge runs in CI; Confident AI or any SaaS; real data. It stays inside the approved MVP: a test tool over
fictitious data.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `rag-quality-scoring`: judged correctness, error types, controls, correctness labels with stated provenance and the engine-neutral
  results file (added requirements; the existing ones are unchanged).

## Impact

- Code: new isolated project `backend/evaluation_deepeval/`; `backend/tests/evaluation/judge/` (scoring by engine,
  shared transport, trial, results file); `backend/evaluation/ragas_judge.py` imports the shared transport, with the
  same behaviour; unit tests.
- Contracts: `docs/api-spec.yml` and `docs/data-model.md` do not change. No migration.
- Docs: `docs/development_guide.md`, `docs/technical-debt.md`.
- Authorization and data isolation: unchanged.
- Personal data: none; only fictitious material.
- External services: Gemini as judge (fictitious questions, retrieved fragments, answers and references), free tier
  (TD-063). New third-party dependency `deepeval` with its transitive packages, telemetry ones included, only in the
  isolated project.
- Needs separate authorisation: dependency installation, implementation, and each run with Gemini.
