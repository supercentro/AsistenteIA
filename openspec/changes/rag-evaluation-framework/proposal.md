# Proposal

## Why

The offline harness measures retrieval, refusal and citations, but nothing measures whether an answer is faithful to its context, relevant or correct, nor how long it takes or how many tokens it uses. Without that, a change of prompt, model or retrieval cannot be compared with today's behaviour (Jira KAN-5).

## What Changes

- Add judge-scored metrics (faithfulness, answer relevancy, reference answer coverage) over the **archived** Gemini answers of 2026-12-05, without generating them again.
- Add owner-validated reference answers for the 32 `answerable` and `follow_up` cases of golden set `v0.2-draft`.
- Add latency and token figures to the harness `answers` mode.
- Publish a baseline report and a comparison command for later runs.
- Choose **one** scoring tool by a gated spike: RAGAS first; DeepEval only if RAGAS fails a gate.
- Keep the scoring dependencies in an isolated project with its own lock file; the product images, `backend/pyproject.toml` and `backend/uv.lock` do not change.
- Correct the record that no answers baseline exists (`rag-evaluation` purpose and TD-067): the runs of 2026-12-05 completed 45 answers each.

Out of scope: CI/CD integration (later story); any change to retrieval, prompt, model, embeddings or other product behaviour; follow-up retrieval experiments and the code of the paused worktrees; golden set `v0.3-draft`; SaaS dashboards; real data; changes to the workflow, standards, skills or hooks. The change stays inside the approved MVP: it is a test tool over fictitious data.

## Capabilities

### New Capabilities

- `rag-quality-scoring`: judge-scored quality metrics of stored answers, their reference answers, request budget, baseline and comparison.

### Modified Capabilities

- `rag-evaluation`: the answers mode also reports latency and token usage (added requirement; existing ones are unchanged).

## Impact

- Code: `backend/tests/evaluation/` (new scoring, comparison and measurement modules), new isolated project `backend/evaluation/`. No file under `backend/app` or `frontend/`.
- Contracts: `docs/api-spec.yml` and `docs/data-model.md` do not change. No migration.
- Docs: `docs/development_guide.md`, `docs/technical-debt.md`.
- Authorization and isolation: unchanged; contexts are rebuilt through the production read path with its repository authorization.
- Personal data: none; only fictitious material.
- External services: Gemini, as judge (questions, retrieved fictitious text, answers and references are sent), free tier (TD-063). New third-party libraries in the isolated project.
- Needs separate authorisation: dependency installation, implementation, and every run with Gemini.
