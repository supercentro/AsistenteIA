# Proposal

> Planned and implemented on 2026-12-10 with the owner's authorisation: M1 to M5, M7 and M8 approved, M6 resolved from those criteria, the new table with its grants approved (R-D7) for code and disposable environments only. Published through Pull Request #75, merged into `main` as `2672b95` on 2026-12-10 with the CI of `main` green, and off by default. The migration has not been applied to any persistent database.

## Delivery stages

- **Stage A (this change):** measurement and the command-line report. Complete and delivered on its own; it needs nothing from stage B.
- **Stage B (change `llm-usage-dashboard`, planned apart and not part of this delivery):** an `admin` role and a visual dashboard over these records. It depends on this change being merged and archived; it will modify the requirement on who reads the records.

## Why

The product cannot say how much of the model it uses. Tokens returned by the provider are discarded, latency and failures only reach unstructured log lines, and one student question can silently become **six** provider requests (the client library retries on its own; measured, `reports/`). With a free tier limited by requests, and before any feature that adds model calls, the owner needs to know consumption, failures and an estimate of cost.

## What Changes

- One record per **logical** model call of the chat: model, outcome, latency, number of HTTP attempts, tokens reported by the provider. **No question, answer, fragment, student, subject, conversation or message identifier.**
- A new table (migration), with the application role limited to inserting and the command-line role to reading and purging.
- An administrative command: totals per day and model, estimated cost from configured prices, budget thresholds with a non-zero exit, and purge by retention.
- Measuring never changes the chat: same answers, same errors, same retries; a failure to record is logged and ignored.
- Off by default.

Not changed: API contract, interface, prompts, retries and timeouts of the provider client, existing tables and grants. Out of scope: per-student or per-subject figures, quotas that block questions, a dashboard, embeddings (local), the evaluation harness (it has its ledger), caching or reducing consumption.

## Capabilities

### New Capabilities
- `llm-usage-metering`: what is recorded about each model call, who may read it, how cost is estimated and what happens when measuring fails.

### Modified Capabilities
- none (the behaviour of `rag-chat` does not change; the guarantee is stated in the new capability).

## Impact

- Code (when implemented): `llm_service.py` (capture of usage and attempts), the chat endpoint (record after generation), a repository and model, `db_privileges.py`, one Alembic migration, `cli.py`, `config.py` and `.env.example`.
- Docs: `data-model.md`, `development_guide.md`, `technical-debt.md`. `api-spec.yml`: no change.
- Dependencies: none new. Deployment order: `db-migrate` (table and grants) before switching the capability on.
- Governance: `llm-usage-metering` is in the roadmap (R0) but not listed in `base-standards.md` §8; the owner's approval of the scope is required, and recording it there would be a change of a standard that this planning does not make.
