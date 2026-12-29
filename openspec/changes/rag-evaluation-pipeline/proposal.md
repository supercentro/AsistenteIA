# Proposal

## Why

Phase 1 decides whether a stored judged run got worse, but no new run can be produced without chaining several commands by hand, and nothing is calibrated, so no run can ever read `ok` (TD-121). Jira KAN-8, phase 2 of 2; decisions D1 to D5 approved by the owner on 2026-12-25.

## What Changes

- One operator command that chains the existing stages: retrieval check, answers, export, RAGAS, DeepEval, result files and assessment report.
- A plan mode that sends nothing and states the worst-case cost and what it depends on.
- One budget authorisation per run, reserved whole before the first request and shared by the three stages.
- Resumption, the answers stage included: what was obtained is never asked again.
- DeepEval in a one-pass regression mode (no second pass, no controls, no labels).
- Calibration: a command that derives noise and mean threshold from at least three repeated runs; the entry is published by the owner in a pull request.
- Each result file records why a judged case is absent. A case answered in the reference that now retrieves nothing is an observed regression.
- The expected judged cases are recorded, so a short reference reads incomplete.
- A newly answered case makes a calibrated run read `review`.
- After the pilot run (2026-12-26): a versioned refusal rule with three classes (answered, abstention, partial refusal). A partial refusal is judged and stays in the means; against an answered reference it counts as a lost answer.
- After the pilot run: one more attempt, blind to any value, for a score whose judge output is unusable. Calibration still requires whole runs.
- After the second pilot run (2026-12-27): one more attempt for an answer call that fails for a passing reason, taken from the margin of the reservation.
- After the second pilot run: every provider request records its duration and outcome, and an unusable judge output is kept in the trace.
- Before the new calibration: a bounded RAGAS diagnostic on the two archived inputs that gave no score, with its own authorisation; the owner reads it before any measurement run. Model, evaluation format and token limits do not change.
- After `diagnostic-1` (2026-12-27, both inputs `reproducible`): a second diagnostic compares, on the same two inputs, the function call of today with a JSON schema response, and checks the extracted statements against a list fixed beforehand. It adopts nothing: the pipeline keeps its format, model and token limit.
- After `comparison-1` (2026-12-27, reads `meets`: function call 0 of 10 usable, JSON schema 10 of 10 with full coverage; verdicts not measured): a bounded validation of both formats on cases that work today, all three RAGAS metrics, with expected verdicts fixed beforehand, before any adoption or calibration. Extraction and generated questions are judged against what the current format does on the same texts; usable output, the controls, non-committal answers and 90 % of right verdicts are absolute (changed on 2026-12-28, before any run).
- After `validation-1` (JSON schema not adopted), approved by the owner on 2026-12-28 as a plan: a bounded experiment that changes only the judge model, on the same inputs, format and criteria, to learn whether the unusable outputs depend on the model. It adopts nothing.

Out of scope: running or uploading evaluations from the product, any provider call from CI or a test, changes to the CI workflow, real conversations or real data, a new golden set, another generator model, adopting another judge model (only compared, in the diagnostic), changing a reference or publishing a result automatically, a gate that blocks merges, any database change.

## Capabilities

### New Capabilities
- `rag-evaluation-pipeline`: orchestration, budget, resumption, isolation and calibration of a full evaluation run.

### Modified Capabilities
- `rag-regression-detection`: absent reasons, expected cases, new answers, calibration evidence.
- `rag-quality-scoring`: one-pass regression mode of the judged correctness.
- `ai-quality-dashboard`: the assessment shows why a reference answer was lost or a case is absent; a partial refusal is marked.

## Impact

- **Scope (base-standards §8):** inside it. Operator tooling over the fictitious golden set, and figures the `admin` role already reads. §8 does not change.
- **Authorization and isolation:** no new operation, role or switch. The pipeline uses its own disposable database and network and never touches a running stack.
- **Personal data:** none. Fictitious data only; result files hold figures and case identifiers.
- **External services:** Gemini, only in a run the owner authorises in the ledger. No test, task or CI job of this change calls it. The content of the fictitious set is sent to the free tier, as today (TD-063). The contingency arm of the judge model experiment would send it to OpenAI, a paid provider not used today: it needs its own owner decision.
- **Contracts:** `docs/api-spec.yml` gains two fields of `assessment`, the lost-answer reason `partial_refusal` and a case flag; `quality-results/1` gains the optional `absent` list, `configuration` digest and per-case `partial_refusal`.
- **Comparability:** the refusal rule and the retry rule enter the metric settings, so new runs form a new series. The retry of answers and the diagnostics change the code, so the series of `run-2` ends too: both real runs are pilot evidence. The archived runs stay published and are not compared with new ones; the owner chooses a new reference. `docs/data-model.md` does not change.
- **Code:** `backend/tests/evaluation/` (pipeline, answers checkpoint, calibration), `backend/evaluation_deepeval/score.py`, `backend/app` (quality schemas, repository, assessment), the quality page. No new dependency, except an OpenAI client in the RAGAS image if the contingency arm is ever approved.
- **Technical debt:** addresses TD-121 (2), (4), (7), (8) and (9), measures (3), and narrows (1). (5) and (6) stay.
