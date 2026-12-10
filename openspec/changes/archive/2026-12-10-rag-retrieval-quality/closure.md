# Closure of `rag-retrieval-quality`: closed without adoption

Owner decision, 2026-12-10. State: **CLOSED WITHOUT ADOPTION**. `CHAT_RETRIEVAL_CONTEXT` stays `none`. The experimental feature was never committed or deployed: `main` never contained it.

## Historical results, not reproducible from the repository

Every figure of this change is a **historical record** of a measurement made on 2026-12-09 and 2026-12-10. It **cannot be reproduced from the published repository**: the contextual retrieval, the comparison command and their tests were never committed, in any branch. At the time of closure they existed only as uncommitted files in a local worktree of the owner's machine, which is no guarantee that they are kept. The reports, the digests (`command_sha256` included) and the task and mutation records that name those files can be read but not re-run or verified against them.

## Outcome (valid evidence: protocol 2)

On the development part no variant met the frozen criteria; the held-out part was not run. Follow-up Hit@5 went from 0.750 to 0.875 in every variant (+2 of 16, one short of the required +3, p = 0.25). V1 and V2 also lost 3 independent questions at Hit@1 and precision. V3 at 0.45 missed only the gain and the latency criteria: an untested hypothesis seen after sweeping four constants, **not a validated or successfully calibrated result**. The code constant (0.50) was never calibrated. Latency was not measured reliably. Details: `reports/2026-12-10-results-and-recommendation.md`.

Protocol 1 reports (`...-wip-v3sim*`) are superseded (V3 always ran at 0.50; isolation and model-call criteria could not fail) and are kept unchanged. Protocol 2 reports are `...-wip-p2-v3sim*`.

## Keeping the harness is not publishing the feature

The comparison command (`context_comparison.py`) cannot run without the experimental production code: it imports `app.services.retrieval_context`, wraps `rag_service.is_confident` and sets `chat_retrieval_context`. So it cannot be published as it is without publishing the feature.

### Step 1 - what is published (no file under `backend/app`)

Decided by the owner on 2026-12-10, with one change to the proposal: the historical set stays the default of the harness, so `v0.3-draft` lives apart.

| file | content |
|---|---|
| `backend/tests/evaluation/golden_set_v0_3/` | `v0.3-draft`: the 76 historical cases and corpus (copies) plus 78 fictitious cases **pending the owner's review**, none marked for the model |
| `backend/tests/evaluation/cases.py` | the new case kinds, split and tags |
| `backend/tests/evaluation/runner.py` | the cleanup message names the exception kinds |
| `backend/tests/unit/test_evaluation_golden_set_v0_3.py`, `test_evaluation_cleanup.py` | tests of both |
| `docs/technical-debt.md` (TD-091, TD-092), `docs/lessons-learned.md` (L67 to L69) | debt and lessons |
| this archived change | the record of the experiment |

`backend/tests/evaluation/golden_set/` is untouched (v0.2-draft, 76 cases). Verification: `reports/2026-12-10-step-1-closure-verification.md`.

The advisory lock that stops two runs from sharing a database is **not** published: it lives in the unpublished command, and wiring it into the historical command would change its behaviour (TD-092).

### Step 2 - the comparison command, a later change of its own

Move the construction of the contextual query into `tests/evaluation/` and have the harness run the production `prepare` with an embedder that receives the arm's text, so `backend/app` stays identical to `main`. Then publish the command, its tests, the advisory lock and the `retrieval-quality-evaluation` spec. It needs its own authorisation, including a new development run to show it reproduces the protocol 2 rankings. Until then the command is not versioned: it exists only as a local uncommitted file.

### Never published by this closure

`backend/app/services/retrieval_context.py`, the changes in `rag_service.py` and `core/config.py`, `.env.example`, `test_retrieval_context.py`, `test_rag_service_context.py`, `test_settings_retrieval_context.py`, the line in `test_worker_settings.py`; and for now `context_comparison.py`, `test_evaluation_context.py`, `test_evaluation_wiring.py`, `test_evaluation_isolation.py`. None of them is versioned; at closure they were left untouched as uncommitted files in the local worktree of the experiment.

## Archive

`openspec archive rag-retrieval-quality --skip-specs`: no spec is synced. `rag-chat` requirements were not adopted (`rejected/`); `retrieval-quality-evaluation` waits for step 2. Archived: proposal, design, tasks (unchecked boxes included), this file, both spec texts and every report. Note: archived reports name files that step 1 does not publish.

## Residual findings

1. No test ran the measurement end to end; `command_sha256` covered only the comparison command. Both statements are about the unversioned command.
2. `is_confident` binds its default at import; the comment calling 0.50 calibrated is false. Both only in unpublished code.
3. `main` has **no** lock against two runs sharing one disposable database (TD-092). The lock written during the experiment is part of the unversioned command and covered only that command.
4. The baseline lets 5 of 6 unanswerable questions with history pass the threshold. This is today's behaviour of `main`.
5. Dev and held-out share one author and corpus; owner review pending. The held-out part has been seen by no measurement, but its author knows it.
6. Latency measurement unreliable.

## Digests

The digests of `reports/frozen-protocol.md` are of the working-copy bytes at the time of the measurement (Windows checkout, CRLF in some files). A checkout with other line endings gives other digests for the same content. The `v0.3` digest `a7330da0…` refers to the set as it was then, in the directory of the default set.
