# Proposal

## Why

The judged quality results of the RAG (RAGAS, change `rag-evaluation-framework`; DeepEval, change `deepeval-answer-correctness`) exist only as files inside archived changes. An administrator cannot read them in the product, compare runs or see the cases behind a figure. Jira KAN-7; scope and decisions D1 to D3 approved by the owner on 2026-12-24.

## What Changes

- A read-only screen «Calidad de IA» (`/admin/quality`) for the `admin` role, with the tabs Resumen, Ejecuciones, Comparativas and Detalle por caso. Mockups in `mockups/` (light and dark) are the primary visual reference, within the design of KAN-2.
- Three `GET` operations under `/api/v1/admin/rag-quality/`.
- D1: the results ship as versioned files with the backend (`quality-results/1`, plus a manifest). No database table, no migration, no upload or import in the interface.
- D2: case detail has identifiers, scores, error types and abstention flags. No question, answer, reference or fragment text.
- D3: the MVP scope is widened: base-standards §8 records that the `admin` role also reads the evaluation results of the fictitious golden set. `readme.md` is not edited without a separate permission.
- Switched off by default (`AI_QUALITY_DASHBOARD_ENABLED`, `VITE_AI_QUALITY_DASHBOARD_ENABLED`).

## Capabilities

### New Capabilities
- `ai-quality-dashboard`: reading, presenting and comparing stored judged evaluation results, for administrators.

### Modified Capabilities
- `frontend-app-shell`: the administrator navigation offers the quality screen next to the usage screen, each under its own switch.

## Impact

- **Authorization:** new operations admitted to `admin` only (existing second factor). No change to what `admin` reaches of course data.
- **Data isolation and personal data:** no database read beyond authentication. The files hold only figures about the fictitious golden set; nothing about users, subjects or conversations.
- **External services:** none. No Gemini call and no model client in this path.
- **Contracts:** `docs/api-spec.yml` changes; `docs/data-model.md` does not.
- **Code:** new backend router, service, file repository, schemas, settings and data folder; new frontend page, service, hook and components. No new dependency.
- **Out of scope:** running evaluations, uploading results, CI gates, scoring real conversations, citation and retrieval metrics, measuring latency, exports.
